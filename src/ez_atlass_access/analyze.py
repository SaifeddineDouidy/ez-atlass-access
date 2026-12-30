"""End-to-end GeoJSON accessibility analysis and site recommendation pipeline."""

import math
from typing import Any

from ez_atlass_access.access import haversine_km, score_settlement_access, select_optimal_sites
from ez_atlass_access.manpower import attach_manpower


def _sanitize_json_value(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def _to_point_feature(
    item: dict[str, Any],
    *,
    category: str,
    target_service: str,
) -> dict[str, Any]:
    props = {
        key: _sanitize_json_value(val)
        for key, val in item.items()
        if key not in {"lat", "lon"}
    }
    props["category"] = category
    props["target_service"] = target_service
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [item["lon"], item["lat"]]},
        "properties": props,
    }


def _extract_point_records(
    geojson: dict[str, Any],
    *,
    category: str | None = None,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for feature in geojson.get("features", []):
        if not isinstance(feature, dict):
            continue
        geom = feature.get("geometry") or {}
        if geom.get("type") != "Point":
            continue
        coords = geom.get("coordinates")
        if not isinstance(coords, list) or len(coords) < 2:
            continue
        props = feature.get("properties") or {}
        if category is not None and props.get("category") != category:
            continue
        records.append(
            {
                **props,
                "id": props.get("id", props.get("osm_id")),
                "lon": float(coords[0]),
                "lat": float(coords[1]),
            }
        )
    return records


def _build_road_grid(osm_geojson: dict[str, Any], cell_deg: float = 0.05) -> dict[tuple[int, int], list[tuple[float, float]]]:
    """Index OSM road & pista vertices into a coarse spatial grid for fast proximity lookup."""
    grid: dict[tuple[int, int], list[tuple[float, float]]] = {}
    for feature in osm_geojson.get("features", []):
        if not isinstance(feature, dict):
            continue
        props = feature.get("properties") or {}
        if props.get("category") not in {"road", "pista"}:
            continue
        geom = feature.get("geometry") or {}
        if geom.get("type") != "LineString":
            continue
        coords = geom.get("coordinates")
        if not isinstance(coords, list):
            continue
        # Sample every 3rd vertex (always including endpoints) for speed on 50k+ road segments
        step = max(1, len(coords) // 4) if len(coords) > 8 else 1
        sampled = coords[::step]
        if coords and sampled[-1] != coords[-1]:
            sampled.append(coords[-1])
        for pt in sampled:
            if isinstance(pt, list) and len(pt) >= 2:
                lon, lat = float(pt[0]), float(pt[1])
                key = (math.floor(lat / cell_deg), math.floor(lon / cell_deg))
                grid.setdefault(key, []).append((lat, lon))
    return grid


def _attach_road_distances(
    records: list[dict[str, Any]],
    osm_geojson: dict[str, Any],
    cell_deg: float = 0.05,
) -> list[dict[str, Any]]:
    grid = _build_road_grid(osm_geojson, cell_deg=cell_deg)
    if not grid:
        return records
    enriched: list[dict[str, Any]] = []
    for rec in records:
        if rec.get("road_distance_km") is not None:
            enriched.append(rec)
            continue
        lat, lon = float(rec["lat"]), float(rec["lon"])
        cy, cx = math.floor(lat / cell_deg), math.floor(lon / cell_deg)
        min_km = math.inf
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for r_lat, r_lon in grid.get((cy + dy, cx + dx), ()):
                    min_km = min(min_km, haversine_km(lat, lon, r_lat, r_lon))
        if math.isfinite(min_km):
            enriched.append({**rec, "road_distance_km": round(min_km, 2)})
        else:
            enriched.append(rec)
    return enriched


def analyze_region(
    osm_geojson: dict[str, Any],
    settlements: dict[str, Any],
    category: str = "school",
    k: int = 3,
    max_minutes: float = 45.0,
    coverage_radius_km: float = 5.0,
    season: str = "summer",
) -> dict[str, Any]:
    """Run access-gap scoring and buildable site selection from GeoJSON inputs."""
    facilities = _extract_point_records(osm_geojson, category=category)
    settlement_records = _attach_road_distances(_extract_point_records(settlements), osm_geojson)

    scored = score_settlement_access(
        settlement_records,
        facilities,
        max_minutes=max_minutes,
        season=season,
    )
    underserved = [item for item in scored if item["underserved"]]
    recommended = select_optimal_sites(
        underserved,
        k=k,
        coverage_radius_km=coverage_radius_km,
        season=season,
    )

    features = [
        _to_point_feature(item, category="underserved_douar", target_service=category)
        for item in underserved
    ]
    features.extend(
        _to_point_feature(
            {
                **attach_manpower(site, category),
                "coverage_radius_km": site.get("effective_radius_km", coverage_radius_km),
            },
            category="recommended_site",
            target_service=category,
        )
        for site in recommended
    )
    return {"type": "FeatureCollection", "features": features}
