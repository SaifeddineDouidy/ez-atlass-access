"""End-to-end GeoJSON accessibility analysis and site recommendation pipeline."""

import math
from typing import Any

from ez_atlass_access.access import score_settlement_access, select_optimal_sites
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
    settlement_records = _extract_point_records(settlements)

    scored = score_settlement_access(
        settlement_records,
        facilities,
        max_minutes=max_minutes,
        season=season,
    )
    underserved = [item for item in scored if item["underserved"]]
    recommended = select_optimal_sites(underserved, k=k, coverage_radius_km=coverage_radius_km)

    features = [
        _to_point_feature(item, category="underserved_douar", target_service=category)
        for item in underserved
    ]
    features.extend(
        _to_point_feature(
            {**attach_manpower(site, category), "coverage_radius_km": coverage_radius_km},
            category="recommended_site",
            target_service=category,
        )
        for site in recommended
    )
    return {"type": "FeatureCollection", "features": features}
