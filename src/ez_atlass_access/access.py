"""Terrain-adjusted accessibility scoring and optimal facility placement."""

import math
from typing import Any

EARTH_RADIUS_KM = 6371.0088
DEFAULT_MAX_SLOPE_DEG = 15.0
DEFAULT_MIN_OUED_DISTANCE_M = 50.0
VALID_SEASONS = ("summer", "winter")
WINTER_TERRAIN_FACTOR = 1.85
WINTER_SNOWLINE_ELEVATION_M = 1800.0
WINTER_SNOW_MULTIPLIER = 1.35
SENTINEL2_NDSI_SNOW_THRESHOLD = 0.4


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers between two WGS84 coordinates."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _is_finite_number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def _resolve_snow_risk(settlement: dict[str, Any], season: str) -> tuple[bool, str | None]:
    if season != "winter":
        return False, None
    snow_flag = settlement.get("snow_covered")
    if isinstance(snow_flag, bool):
        return snow_flag, "sentinel2_ndsi"
    ndsi = settlement.get("sentinel_ndsi")
    if _is_finite_number(ndsi):
        return float(ndsi) > SENTINEL2_NDSI_SNOW_THRESHOLD, "sentinel2_ndsi"
    elev = settlement.get("elevation_m")
    if _is_finite_number(elev):
        return float(elev) >= WINTER_SNOWLINE_ELEVATION_M, "elevation_baseline"
    return False, "elevation_baseline"


def score_settlement_access(
    settlements: list[dict[str, Any]],
    facilities: list[dict[str, Any]],
    max_minutes: float = 45.0,
    walk_kmh: float = 4.0,
    terrain_factor: float = 1.35,
    season: str = "summer",
) -> list[dict[str, Any]]:
    """Score each settlement by terrain-adjusted walking time to its nearest facility.

    terrain_factor > 1.0 accounts for High Atlas mountain slope and path winding
    relative to straight-line Haversine distance. In winter mode (Nov-Mar),
    unpaved pista friction rises (1.85x) and douars at/above the 1,800m snowline
    incur an additional 1.35x snow-cover penalty (see ADR-0003).
    """
    if walk_kmh <= 0:
        raise ValueError("walk_kmh must be positive")
    if terrain_factor <= 0:
        raise ValueError("terrain_factor must be positive")
    if season not in VALID_SEASONS:
        raise ValueError(f"season must be one of {VALID_SEASONS}")

    base_factor = (
        WINTER_TERRAIN_FACTOR if (season == "winter" and terrain_factor == 1.35) else terrain_factor
    )

    scored: list[dict[str, Any]] = []
    for settlement in settlements:
        snow_risk, snow_source = _resolve_snow_risk(settlement, season)
        if not facilities:
            scored.append(
                {
                    **settlement,
                    "nearest_facility_id": None,
                    "distance_km": math.inf,
                    "travel_minutes": math.inf,
                    "underserved": True,
                    "season": season,
                    "winter_snow_risk": snow_risk,
                    "snow_source": snow_source,
                }
            )
            continue

        nearest_id: Any = None
        min_dist = math.inf
        for facility in facilities:
            dist = haversine_km(
                float(settlement["lat"]),
                float(settlement["lon"]),
                float(facility["lat"]),
                float(facility["lon"]),
            )
            if dist < min_dist:
                min_dist = dist
                nearest_id = facility.get("id")

        effective_factor = base_factor * (WINTER_SNOW_MULTIPLIER if snow_risk else 1.0)
        travel_minutes = (min_dist * effective_factor / walk_kmh) * 60.0
        scored.append(
            {
                **settlement,
                "nearest_facility_id": nearest_id,
                "distance_km": round(min_dist, 3),
                "travel_minutes": round(travel_minutes, 1),
                "underserved": travel_minutes > max_minutes,
                "season": season,
                "winter_snow_risk": snow_risk,
                "snow_source": snow_source,
            }
        )
    return scored


def is_site_buildable(
    candidate: dict[str, Any],
    max_slope_deg: float = DEFAULT_MAX_SLOPE_DEG,
    min_oued_distance_m: float = DEFAULT_MIN_OUED_DISTANCE_M,
) -> bool:
    """Return False if a candidate violates hard mountain buildability constraints."""
    slope = candidate.get("slope_deg")
    if slope is not None and float(slope) > max_slope_deg:
        return False
    oued_dist = candidate.get("oued_distance_m")
    return not (oued_dist is not None and float(oued_dist) < min_oued_distance_m)


def _suitability_multiplier(
    candidate: dict[str, Any],
    max_slope_deg: float,
) -> float:
    """Weight buildable sites in (0, 1]: gentler slopes and closer roads score higher."""
    raw_slope = candidate.get("slope_deg")
    slope = float(raw_slope) if _is_finite_number(raw_slope) else (max_slope_deg * 0.5)
    raw_road = candidate.get("road_distance_km")
    road_km = float(raw_road) if _is_finite_number(raw_road) else 0.0
    slope_score = max(0.2, 1.0 - (max(0.0, slope) / max(max_slope_deg, 1.0)) * 0.5)
    road_score = 1.0 / (1.0 + max(0.0, road_km) * 0.15)
    return round(slope_score * road_score, 4)


def select_optimal_sites(
    underserved_settlements: list[dict[str, Any]],
    k: int = 3,
    coverage_radius_km: float = 5.0,
    max_slope_deg: float = DEFAULT_MAX_SLOPE_DEG,
    min_oued_distance_m: float = DEFAULT_MIN_OUED_DISTANCE_M,
    season: str = "summer",
) -> list[dict[str, Any]]:
    """Greedy maximum-coverage location-allocation over buildable underserved sites.

    Rejects candidates violating slope/oued constraints (see docs/research/mountain-site-suitability.md),
    then ranks viable candidates by newly covered population weighted by terrain & road suitability.
    In winter mode, shrinks effective walking catchment radius (~0.73x) and boosts weight (1.35x)
    for snow-risk douars so site placement responds to High Atlas winter isolation.
    """
    if k <= 0 or not underserved_settlements:
        return []
    if coverage_radius_km <= 0:
        raise ValueError("coverage_radius_km must be positive")
    if season not in VALID_SEASONS:
        raise ValueError(f"season must be one of {VALID_SEASONS}")

    effective_radius_km = (
        coverage_radius_km * (1.35 / WINTER_TERRAIN_FACTOR)
        if season == "winter"
        else coverage_radius_km
    )

    uncovered_indices = set(range(len(underserved_settlements)))
    buildable_indices = {
        idx
        for idx, item in enumerate(underserved_settlements)
        if is_site_buildable(item, max_slope_deg=max_slope_deg, min_oued_distance_m=min_oued_distance_m)
    }
    selected: list[dict[str, Any]] = []

    for _ in range(k):
        if not uncovered_indices or not buildable_indices:
            break

        best_candidate: int | None = None
        best_covered: list[int] = []
        best_pop = 0
        best_score = -1.0

        for idx in sorted(buildable_indices):
            cand = underserved_settlements[idx]
            covered_now = [
                other_idx
                for other_idx in uncovered_indices
                if haversine_km(
                    float(cand["lat"]),
                    float(cand["lon"]),
                    float(underserved_settlements[other_idx]["lat"]),
                    float(underserved_settlements[other_idx]["lon"]),
                )
                <= effective_radius_km
            ]
            pop = sum(int(underserved_settlements[i].get("population", 1)) for i in covered_now)
            if pop <= 0:
                continue
            weighted_pop = sum(
                int(underserved_settlements[i].get("population", 1))
                * (
                    WINTER_SNOW_MULTIPLIER
                    if (season == "winter" and underserved_settlements[i].get("winter_snow_risk"))
                    else 1.0
                )
                for i in covered_now
            )
            suitability = _suitability_multiplier(cand, max_slope_deg=max_slope_deg)
            weighted_score = weighted_pop * suitability
            if weighted_score > best_score:
                best_score = weighted_score
                best_pop = pop
                best_candidate = idx
                best_covered = covered_now

        if best_candidate is None:
            break

        chosen = underserved_settlements[best_candidate]
        site: dict[str, Any] = {
            "candidate_id": chosen.get("id"),
            "name": chosen.get("name"),
            "lat": float(chosen["lat"]),
            "lon": float(chosen["lon"]),
            "covered_population": best_pop,
            "suitability_score": round(best_score, 2),
            "effective_radius_km": round(effective_radius_km, 2),
            "covered_ids": [underserved_settlements[i].get("id") for i in best_covered],
        }
        for key in ("slope_deg", "elevation_m", "road_distance_km", "unmapped_in_osm", "winter_snow_risk"):
            if key in chosen and chosen[key] is not None:
                site[key] = chosen[key]
        selected.append(site)
        uncovered_indices.difference_update(best_covered)
        buildable_indices.discard(best_candidate)

    return selected
