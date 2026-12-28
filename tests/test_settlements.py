import json
from pathlib import Path

from ez_atlass_access.cli import main
from ez_atlass_access.osm import AL_HAOUZ
from ez_atlass_access.settlements import (
    build_settlements_overpass_query,
    normalize_osm_settlements,
)


def test_build_settlements_overpass_query_targets_rural_places() -> None:
    query = build_settlements_overpass_query(AL_HAOUZ)

    bbox = f"({AL_HAOUZ.south},{AL_HAOUZ.west},{AL_HAOUZ.north},{AL_HAOUZ.east})"
    assert bbox in query
    assert '["place"~"^(village|hamlet|isolated_dwelling)$"]' in query


def test_normalize_osm_settlements_parses_population_and_falls_back_by_place_type() -> None:
    raw = {
        "elements": [
            {
                "type": "node",
                "id": 10,
                "lat": 31.136,
                "lon": -7.919,
                "tags": {"place": "village", "name": "Imlil", "population": "1200"},
            },
            {
                "type": "node",
                "id": 11,
                "lat": 31.150,
                "lon": -7.900,
                "tags": {"place": "hamlet", "name": "Douar Armed", "population": "unknown"},
            },
            {
                "type": "node",
                "id": 12,
                "lat": 31.160,
                "lon": -7.880,
                "tags": {"place": "isolated_dwelling"},
            },
            {
                "type": "node",
                "id": 99,
                "lat": 31.200,
                "lon": -7.850,
                "tags": {"place": "city", "name": "Marrakesh"},
            },
        ]
    }

    geojson = normalize_osm_settlements(raw)

    assert geojson["type"] == "FeatureCollection"
    by_id = {f["properties"]["id"]: f for f in geojson["features"]}
    assert set(by_id.keys()) == {"osm-10", "osm-11", "osm-12"}
    assert by_id["osm-10"]["properties"]["population"] == 1200
    assert by_id["osm-11"]["properties"]["population"] > 0
    assert by_id["osm-12"]["properties"]["population"] > 0
    assert by_id["osm-11"]["properties"]["population"] > by_id["osm-12"]["properties"]["population"]


def test_cli_fetch_settlements_writes_valid_geojson(tmp_path: Path) -> None:
    out_file = tmp_path / "settlements.geojson"

    def fake_transport(_query: str) -> dict:
        return {
            "elements": [
                {
                    "type": "node",
                    "id": 42,
                    "lat": 31.14,
                    "lon": -7.91,
                    "tags": {"place": "hamlet", "name": "Douar Tizi"},
                }
            ]
        }

    exit_code = main(
        ["fetch-settlements", "--region", "al-haouz", "--out", str(out_file)],
        transport=fake_transport,
    )
    assert exit_code == 0
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["type"] == "FeatureCollection"
    assert data["features"][0]["properties"]["name"] == "Douar Tizi"


def test_normalize_settlements_rejects_booleans_and_non_finite_coords() -> None:
    raw = {
        "elements": [
            {"type": "node", "id": 1, "lat": True, "lon": -7.9, "tags": {"place": "hamlet"}},
            {"type": "node", "id": 2, "lat": float("nan"), "lon": -7.9, "tags": {"place": "hamlet"}},
            {
                "type": "node",
                "id": 3,
                "lat": 31.1,
                "lon": -7.9,
                "tags": {"place": "hamlet", "population": True},
            },
        ]
    }

    geojson = normalize_osm_settlements(raw)
    assert len(geojson["features"]) == 1
    assert geojson["features"][0]["properties"]["population"] == 150
