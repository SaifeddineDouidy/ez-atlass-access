"""OpenStreetMap rural settlement (douar) ingestion for accessibility analysis."""

import math
from collections.abc import Callable
from typing import Any

from ez_atlass_access.osm import RegionConfig, default_overpass_transport

# Conservative rural population defaults when OSM lacks a numeric population tag.
DEFAULT_POPULATION_BY_PLACE: dict[str, int] = {
    "village": 400,
    "hamlet": 150,
    "isolated_dwelling": 30,
}


def build_settlements_overpass_query(region: RegionConfig) -> str:
    """Build an Overpass QL query for rural settlements (villages, hamlets, dwellings)."""
    bbox = f"({region.south},{region.west},{region.north},{region.east})"
    place_pattern = "|".join(DEFAULT_POPULATION_BY_PLACE.keys())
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
        return raw_value
    if isinstance(raw_value, str):
        digits = raw_value.strip().replace(",", "").replace(" ", "")
        if digits.isdigit() and int(digits) > 0:
            return int(digits)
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
