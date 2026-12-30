"""OpenStreetMap Overpass ingestion for Moroccan rural accessibility."""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OVERPASS_API_URL = "https://overpass-api.de/api/interpreter"
PISTA_HIGHWAY_TYPES = frozenset({"track", "unclassified", "path", "bridleway", "footway"})
UNPAVED_SURFACE_TYPES = frozenset({"unpaved", "dirt", "gravel", "earth", "ground", "sand", "mud"})
CLINIC_AMENITY_TYPES = ("clinic", "hospital", "doctors", "health_post")
HEALTHCARE_CLINIC_TYPES = ("clinic", "centre", "dispensary", "hospital", "doctor")
FACILITY_BBOX_BUFFER_DEG = 0.10


@dataclass(frozen=True)
class RegionConfig:
    name: str
    south: float
    west: float
    north: float
    east: float
    osm_relation_id: int | None = None


AL_HAOUZ = RegionConfig(
    name="Al Haouz",
    south=30.85,
    west=-8.45,
    north=31.65,
    east=-7.15,
    osm_relation_id=2430105,
)

TAROUDANT = RegionConfig(
    name="Taroudant",
    south=29.95,
    west=-9.25,
    north=31.05,
    east=-7.55,
    osm_relation_id=1712796,
)

AZILAL = RegionConfig(
    name="Azilal",
    south=31.45,
    west=-7.15,
    north=32.35,
    east=-5.85,
    osm_relation_id=1709150,
)


def build_overpass_query(region: RegionConfig) -> str:
    """Build an Overpass QL query for schools, clinics/hospitals, and roads/pistas.

    Facilities are queried with a +0.10 deg (~11 km) buffer so border douars
    still see real schools/clinics located just across provincial boundaries.
    """
    bbox = f"({region.south},{region.west},{region.north},{region.east})"
    f_bbox = (
        f"({region.south - FACILITY_BBOX_BUFFER_DEG:.4f},"
        f"{region.west - FACILITY_BBOX_BUFFER_DEG:.4f},"
        f"{region.north + FACILITY_BBOX_BUFFER_DEG:.4f},"
        f"{region.east + FACILITY_BBOX_BUFFER_DEG:.4f})"
    )
    clinic_pattern = "|".join(CLINIC_AMENITY_TYPES)
    healthcare_pattern = "|".join(HEALTHCARE_CLINIC_TYPES)
    return (
        "[out:json][timeout:60];\n"
        "(\n"
        f'  nwr["amenity"="school"]{f_bbox};\n'
        f'  nwr["amenity"~"^({clinic_pattern})$"]{f_bbox};\n'
        f'  nwr["healthcare"~"^({healthcare_pattern})$"]{f_bbox};\n'
        f'  way["highway"]{bbox};\n'
        ");\n"
        "out body geom;\n"
    )


def _classify_tags(tags: dict[str, Any]) -> str | None:
    amenity = tags.get("amenity")
    if amenity == "school":
        return "school"
    if amenity in CLINIC_AMENITY_TYPES or tags.get("healthcare") in HEALTHCARE_CLINIC_TYPES:
        return "clinic"
    highway = tags.get("highway")
    if highway:
        is_pista = highway in PISTA_HIGHWAY_TYPES or tags.get("surface") in UNPAVED_SURFACE_TYPES
        return "pista" if is_pista else "road"
    return None


def _valid_coord(point: Any) -> list[float] | None:
    if (
        isinstance(point, dict)
        and isinstance(point.get("lat"), (int, float))
        and isinstance(point.get("lon"), (int, float))
    ):
        return [float(point["lon"]), float(point["lat"])]
    return None


def _collect_coords(element: dict[str, Any]) -> list[list[float]]:
    points: list[Any] = []
    if isinstance(element.get("geometry"), list):
        points.extend(element["geometry"])
    elif isinstance(element.get("members"), list):
        for member in element["members"]:
            if isinstance(member, dict) and isinstance(member.get("geometry"), list):
                points.extend(member["geometry"])
    return [coord for pt in points if (coord := _valid_coord(pt)) is not None]


def _extract_geometry(element: dict[str, Any], category: str) -> dict[str, Any] | None:
    is_linear = category in {"road", "pista"}
    if element.get("type") == "node":
        if is_linear:
            return None
        coord = _valid_coord(element)
        return {"type": "Point", "coordinates": coord} if coord else None

    coords = _collect_coords(element)
    if not coords:
        return None

    if is_linear:
        if len(coords) < 2:
            return None
        return {"type": "LineString", "coordinates": coords}

    # Approximate area/multipolygon facility location with vertex-average centroid.
    avg_lon = sum(c[0] for c in coords) / len(coords)
    avg_lat = sum(c[1] for c in coords) / len(coords)
    return {"type": "Point", "coordinates": [avg_lon, avg_lat]}


def normalize_osm_elements(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize raw Overpass JSON elements into a GeoJSON FeatureCollection."""
    features: list[dict[str, Any]] = []
    for element in raw_payload.get("elements", []):
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        category = _classify_tags(tags)
        if category is None:
            continue
        geometry = _extract_geometry(element, category)
        if geometry is None:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "osm_id": element.get("id"),
                    "osm_type": element.get("type"),
                    "category": category,
                    "name": tags.get("name"),
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


OVERPASS_FALLBACK_URLS = (
    OVERPASS_API_URL,
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)


def default_overpass_transport(
    query: str,
    timeout: int = 90,
    max_rounds: int = 2,
    retry_delay_s: float = 3.0,
) -> dict[str, Any]:
    """Send an Overpass QL query to public Overpass mirrors with retry and fallback."""
    data = urlencode({"data": query}).encode("utf-8")
    last_exc: Exception | None = None
    for round_idx in range(max_rounds):
        for endpoint in OVERPASS_FALLBACK_URLS:
            request = Request(
                endpoint,
                data=data,
                headers={"User-Agent": "ez-atlass-access/0.3.0"},
            )
            try:
                with urlopen(request, timeout=timeout) as response:
                    return json.loads(response.read().decode("utf-8"))
            except (URLError, TimeoutError, OSError) as exc:
                last_exc = exc
        if round_idx + 1 < max_rounds and retry_delay_s > 0:
            time.sleep(retry_delay_s)
    assert last_exc is not None
    raise last_exc


def fetch_osm_geojson(
    region: RegionConfig,
    transport: Callable[[str], dict[str, Any]] = default_overpass_transport,
) -> dict[str, Any]:
    """Fetch and normalize OSM schools, clinics/hospitals, and roads/pistas for a region."""
    query = build_overpass_query(region)
    raw_payload = transport(query)
    return normalize_osm_elements(raw_payload)
