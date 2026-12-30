from ez_atlass_access.osm import (
    AL_HAOUZ,
    build_overpass_query,
    fetch_osm_geojson,
    normalize_osm_elements,
)


def test_build_overpass_query_for_al_haouz_includes_bbox_and_core_layers() -> None:
    query = build_overpass_query(AL_HAOUZ)

    bbox = f"({AL_HAOUZ.south},{AL_HAOUZ.west},{AL_HAOUZ.north},{AL_HAOUZ.east})"
    assert bbox in query
    assert '["amenity"="school"]' in query
    assert '["amenity"~"^(clinic|hospital|doctors|health_post)$"]' in query
    assert '["healthcare"~"^(clinic|centre|dispensary|hospital|doctor)$"]' in query
    assert '["highway"]' in query
    assert "[out:json]" in query


def test_normalize_osm_elements_maps_schools_clinics_pistas_and_roads() -> None:
    raw = {
        "elements": [
            {
                "type": "node",
                "id": 101,
                "lat": 31.23,
                "lon": -7.91,
                "tags": {"amenity": "school", "name": "Ecole Imlil"},
            },
            {
                "type": "node",
                "id": 102,
                "lat": 31.24,
                "lon": -7.92,
                "tags": {"amenity": "clinic", "name": "Centre de Sante Asni"},
            },
            {
                "type": "way",
                "id": 201,
                "geometry": [
                    {"lat": 31.20, "lon": -7.90},
                    {"lat": 31.21, "lon": -7.89},
                ],
                "tags": {"highway": "track", "surface": "unpaved"},
            },
            {
                "type": "way",
                "id": 202,
                "geometry": [
                    {"lat": 31.30, "lon": -7.95},
                    {"lat": 31.31, "lon": -7.94},
                ],
                "tags": {"highway": "secondary", "name": "R203"},
            },
            {
                "type": "node",
                "id": 999,
                "lat": 31.0,
                "lon": -7.8,
                "tags": {"natural": "tree"},
            },
        ]
    }

    geojson = normalize_osm_elements(raw)

    assert geojson["type"] == "FeatureCollection"
    features = geojson["features"]
    assert len(features) == 4

    by_id = {f["properties"]["osm_id"]: f for f in features}
    assert by_id[101]["geometry"] == {"type": "Point", "coordinates": [-7.91, 31.23]}
    assert by_id[101]["properties"]["category"] == "school"
    assert by_id[101]["properties"]["name"] == "Ecole Imlil"

    assert by_id[102]["geometry"] == {"type": "Point", "coordinates": [-7.92, 31.24]}
    assert by_id[102]["properties"]["category"] == "clinic"

    assert by_id[201]["geometry"] == {
        "type": "LineString",
        "coordinates": [[-7.90, 31.20], [-7.89, 31.21]],
    }
    assert by_id[201]["properties"]["category"] == "pista"

    assert by_id[202]["geometry"]["type"] == "LineString"
    assert by_id[202]["properties"]["category"] == "road"


def test_fetch_osm_geojson_wires_region_query_and_normalizer() -> None:
    captured_queries: list[str] = []

    def fake_transport(query: str) -> dict:
        captured_queries.append(query)
        return {
            "elements": [
                {
                    "type": "node",
                    "id": 501,
                    "lat": 31.18,
                    "lon": -7.93,
                    "tags": {"amenity": "school", "name": "Ecole Toubkal"},
                }
            ]
        }

    result = fetch_osm_geojson(AL_HAOUZ, transport=fake_transport)

    assert len(captured_queries) == 1
    assert f"({AL_HAOUZ.south},{AL_HAOUZ.west},{AL_HAOUZ.north},{AL_HAOUZ.east})" in captured_queries[0]
    assert result["type"] == "FeatureCollection"
    assert len(result["features"]) == 1
    assert result["features"][0]["properties"]["name"] == "Ecole Toubkal"


def test_normalize_handles_relations_unpaved_surface_and_skips_highway_nodes() -> None:
    raw = {
        "elements": [
            {
                "type": "relation",
                "id": 301,
                "members": [
                    {
                        "type": "way",
                        "geometry": [
                            {"lat": 31.20, "lon": -7.90},
                            {"lat": 31.22, "lon": -7.92},
                        ],
                    }
                ],
                "tags": {"amenity": "hospital", "name": "Hopital Provincial Tahanaout"},
            },
            {
                "type": "way",
                "id": 302,
                "geometry": [
                    {"lat": 31.10, "lon": -7.80},
                    {"lat": 31.11, "lon": -7.81},
                ],
                "tags": {"highway": "tertiary", "surface": "gravel"},
            },
            {
                "type": "node",
                "id": 303,
                "lat": 31.15,
                "lon": -7.85,
                "tags": {"highway": "bus_stop"},
            },
        ]
    }

    geojson = normalize_osm_elements(raw)
    by_id = {f["properties"]["osm_id"]: f for f in geojson["features"]}

    assert 303 not in by_id
    assert by_id[301]["geometry"] == {"type": "Point", "coordinates": [-7.91, 31.21]}
    assert by_id[301]["properties"]["category"] == "clinic"
    assert by_id[302]["properties"]["category"] == "pista"
