"""30m Copernicus DEM terrain elevation and slope sampling."""

import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from typing import Any

OPEN_METEO_ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"
MAX_POINTS_PER_BATCH = 100
METERS_PER_DEG_LAT = 111_320.0


def _is_finite_number(value: Any) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
    )


def _require_finite_number(name: str, value: Any) -> float:
    if not _is_finite_number(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _require_positive_step(step_m: Any) -> float:
    if not _is_finite_number(step_m) or step_m <= 0:
        raise ValueError("step_m must be a finite positive number")
    return float(step_m)


def compute_slope_deg(
    elev_n: float,
    elev_s: float,
    elev_e: float,
    elev_w: float,
    *,
    step_m: float = 30.0,
) -> float:
    """Compute terrain slope in degrees from a 4-neighbor N/S/E/W elevation stencil."""
    step = _require_positive_step(step_m)
    en = _require_finite_number("elev_n", elev_n)
    es = _require_finite_number("elev_s", elev_s)
    ee = _require_finite_number("elev_e", elev_e)
    ew = _require_finite_number("elev_w", elev_w)

    span_m = 2.0 * step
    dz_dx = (ee - ew) / span_m
    dz_dy = (en - es) / span_m
    return math.degrees(math.atan(math.hypot(dz_dx, dz_dy)))


def default_elevation_transport(
    points: list[tuple[float, float]],
    *,
    endpoint: str = OPEN_METEO_ELEVATION_URL,
    timeout_s: float = 15.0,
    max_retries: int = 2,
    backoff_s: float = 1.0,
    max_retry_wait_s: float = 5.0,
) -> list[float]:
    """Fetch Copernicus DEM elevations (meters) from Open-Meteo for (lat, lon) pairs."""
    if not points:
        return []
    lats = ",".join(f"{lat:.6f}" for lat, _ in points)
    lons = ",".join(f"{lon:.6f}" for _, lon in points)
    query = urllib.parse.urlencode({"latitude": lats, "longitude": lons})
    req = urllib.request.Request(
        f"{endpoint}?{query}",
        headers={
            "User-Agent": "ez-atlass-access/0.1 (+https://github.com/SaifeddineDouidy/ez-atlass-access)"
        },
        method="GET",
    )
    payload: dict[str, Any] | None = None
    for attempt in range(max_retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            if exc.code not in {429, 503} or attempt == max_retries:
                raise
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            raw_delay = (
                float(retry_after)
                if retry_after and retry_after.isdigit()
                else backoff_s * (2**attempt)
            )
            time.sleep(min(raw_delay, max_retry_wait_s))
        except (urllib.error.URLError, TimeoutError, OSError):
            if attempt == max_retries:
                raise
            time.sleep(min(backoff_s * (2**attempt), max_retry_wait_s))
    assert payload is not None
    elevations = payload.get("elevation")
    if not isinstance(elevations, list) or len(elevations) != len(points):
        raise ValueError("Elevation API returned unexpected elevation count")
    return [_require_finite_number("elevation", val) for val in elevations]


def _stencil_points(lat: float, lon: float, step_m: float) -> list[tuple[float, float]]:
    dlat = step_m / METERS_PER_DEG_LAT
    cos_lat = max(math.cos(math.radians(lat)), 1e-6)
    dlon = step_m / (METERS_PER_DEG_LAT * cos_lat)
    return [
        (lat, lon),
        (lat + dlat, lon),
        (lat - dlat, lon),
        (lat, lon + dlon),
        (lat, lon - dlon),
    ]


def enrich_settlements_with_slope(
    settlements: dict[str, Any],
    *,
    elevation_transport: Callable[[list[tuple[float, float]]], list[float]] = default_elevation_transport,
    step_m: float = 30.0,
    batch_delay_s: float = 0.0,
    best_effort: bool = False,
) -> dict[str, Any]:
    """Attach real DEM elevation_m and slope_deg to each Point settlement feature."""
    step = _require_positive_step(step_m)

    raw_features = settlements.get("features", [])
    point_indices: list[int] = []
    all_stencil_points: list[tuple[float, float]] = []

    for idx, feature in enumerate(raw_features):
        if not isinstance(feature, dict):
            continue
        geom = feature.get("geometry") or {}
        if geom.get("type") != "Point":
            continue
        coords = geom.get("coordinates")
        if not isinstance(coords, list) or len(coords) < 2:
            continue
        raw_lon, raw_lat = coords[0], coords[1]
        if not (_is_finite_number(raw_lon) and _is_finite_number(raw_lat)):
            continue
        point_indices.append(idx)
        all_stencil_points.extend(_stencil_points(float(raw_lat), float(raw_lon), step))

    elevations: list[float] = []
    batch_size = (MAX_POINTS_PER_BATCH // 5) * 5
    for start in range(0, len(all_stencil_points), batch_size):
        if start > 0 and batch_delay_s > 0:
            time.sleep(batch_delay_s)
        batch = all_stencil_points[start : start + batch_size]
        try:
            batch_elevs = elevation_transport(batch)
        except urllib.error.HTTPError as exc:
            if best_effort and exc.code in {429, 503}:
                break
            raise
        except (urllib.error.URLError, TimeoutError, OSError):
            if best_effort:
                break
            raise
        if len(batch_elevs) != len(batch):
            raise ValueError(
                f"elevation_transport returned {len(batch_elevs)} values for {len(batch)} points"
            )
        elevations.extend(batch_elevs)

    enrichment_by_idx: dict[int, tuple[float, float]] = {}
    enriched_count = len(elevations) // 5
    for pos, feat_idx in enumerate(point_indices[:enriched_count]):
        base = pos * 5
        elev_c, elev_n, elev_s, elev_e, elev_w = elevations[base : base + 5]
        center = _require_finite_number("elev_c", elev_c)
        slope = compute_slope_deg(elev_n, elev_s, elev_e, elev_w, step_m=step)
        enrichment_by_idx[feat_idx] = (round(center, 2), round(slope, 2))

    enriched_features: list[dict[str, Any]] = []
    for idx, feature in enumerate(raw_features):
        if idx not in enrichment_by_idx:
            enriched_features.append(feature)
            continue
        elev_m, slope_deg = enrichment_by_idx[idx]
        props = dict(feature.get("properties") or {})
        props["elevation_m"] = elev_m
        props["slope_deg"] = slope_deg
        enriched_features.append(
            {
                **feature,
                "properties": props,
            }
        )

    return {"type": "FeatureCollection", "features": enriched_features}
