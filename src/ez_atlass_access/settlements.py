"""OpenStreetMap rural settlement (douar) ingestion for accessibility analysis."""

import math
from collections.abc import Callable
from typing import Any

from ez_atlass_access.access import haversine_km
from ez_atlass_access.osm import RegionConfig, default_overpass_transport

# Conservative rural population defaults when OSM lacks a numeric population tag.
DEFAULT_POPULATION_BY_PLACE: dict[str, int] = {
    "village": 400,
    "hamlet": 150,
    "isolated_dwelling": 30,
}

# Cap single-node rural douar population so commune-level OSM census tags
# (e.g. Tidili Mesfioua tagged with 21,706 across 30+ villages) do not distort
# rural site placement or staffing estimates.
MAX_SINGLE_DOUAR_POPULATION = 3000


def build_settlements_overpass_query(region: RegionConfig) -> str:
    """Build an Overpass QL query for rural settlements clipped to the true province polygon."""
    place_pattern = "|".join(DEFAULT_POPULATION_BY_PLACE.keys())
    if region.osm_relation_id is not None:
        area_id = 3_600_000_000 + region.osm_relation_id
        return (
            "[out:json][timeout:60];\n"
            f"area({area_id})->.province;\n"
            "(\n"
            f'  node["place"~"^({place_pattern})$"](area.province);\n'
            ");\n"
            "out body;\n"
        )
    bbox = f"({region.south},{region.west},{region.north},{region.east})"
    return (
        "[out:json][timeout:60];\n"
        "(\n"
        f'  node["place"~"^({place_pattern})$"]{bbox};\n'
        ");\n"
        "out body;\n"
    )


def _is_finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _parse_population(raw_value: Any, place_type: str) -> int:
    if isinstance(raw_value, int) and not isinstance(raw_value, bool) and raw_value > 0:
        return min(raw_value, MAX_SINGLE_DOUAR_POPULATION)
    if isinstance(raw_value, str):
        digits = raw_value.strip().replace(",", "").replace(" ", "")
        if digits.isdigit() and int(digits) > 0:
            return min(int(digits), MAX_SINGLE_DOUAR_POPULATION)
    return DEFAULT_POPULATION_BY_PLACE[place_type]


def normalize_osm_settlements(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize raw Overpass rural settlement nodes into a GeoJSON FeatureCollection."""
    features: list[dict[str, Any]] = []
    for element in raw_payload.get("elements", []):
        if not isinstance(element, dict) or element.get("type") != "node":
            continue
        tags = element.get("tags")
        if not isinstance(tags, dict):
            continue
        place_type = tags.get("place")
        if place_type not in DEFAULT_POPULATION_BY_PLACE:
            continue
        lat, lon = element.get("lat"), element.get("lon")
        if not (_is_finite_number(lat) and _is_finite_number(lon)):
            continue
        osm_id = element.get("id")
        if osm_id is None:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [float(lon), float(lat)]},
                "properties": {
                    "id": f"osm-{osm_id}",
                    "osm_id": osm_id,
                    "name": tags.get("name"),
                    "place_type": place_type,
                    "population": _parse_population(tags.get("population"), place_type),
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


def fetch_settlements_geojson(
    region: RegionConfig,
    transport: Callable[[str], dict[str, Any]] = default_overpass_transport,
) -> dict[str, Any]:
    """Fetch and normalize rural settlements for a region."""
    query = build_settlements_overpass_query(region)
    return normalize_osm_settlements(transport(query))


def _extract_point_coords(feature: Any) -> tuple[float, float] | None:
    if not isinstance(feature, dict):
        return None
    geom = feature.get("geometry")
    if not isinstance(geom, dict) or geom.get("type") != "Point":
        return None
    coords = geom.get("coordinates")
    if not isinstance(coords, list) or len(coords) < 2:
        return None
    lon, lat = coords[0], coords[1]
    if not (_is_finite_number(lon) and _is_finite_number(lat)):
        return None
    return (float(lat), float(lon))


def merge_settlement_collections(
    osm_settlements: dict[str, Any],
    ai_settlements: dict[str, Any],
    *,
    dedup_radius_m: float = 300.0,
) -> dict[str, Any]:
    """Merge OSM settlements with AI-detected satellite clusters, deduplicating near OSM points."""
    if not _is_finite_number(dedup_radius_m) or dedup_radius_m <= 0:
        raise ValueError("dedup_radius_m must be a finite positive number")

    dedup_radius_km = float(dedup_radius_m) / 1000.0
    osm_features = list(osm_settlements.get("features") or [])
    osm_points: list[tuple[float, float]] = []
    for feat in osm_features:
        pt = _extract_point_coords(feat)
        if pt is not None:
            osm_points.append(pt)

    merged_features: list[dict[str, Any]] = list(osm_features)
    for feat in ai_settlements.get("features") or []:
        pt = _extract_point_coords(feat)
        if pt is None:
            continue
        lat, lon = pt
        if any(haversine_km(lat, lon, o_lat, o_lon) <= dedup_radius_km for o_lat, o_lon in osm_points):
            continue
        raw_props = feat.get("properties")
        props = dict(raw_props) if isinstance(raw_props, dict) else {}
        props["unmapped_in_osm"] = True
        merged_features.append({**feat, "properties": props})

    return {"type": "FeatureCollection", "features": merged_features}
