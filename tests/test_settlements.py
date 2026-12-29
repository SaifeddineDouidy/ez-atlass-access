import json
from pathlib import Path

import pytest

from ez_atlass_access.cli import main
from ez_atlass_access.osm import AL_HAOUZ
from ez_atlass_access.settlements import (
    build_settlements_overpass_query,
    merge_settlement_collections,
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


def test_merge_settlement_collections_deduplicates_near_osm_and_tags_unmapped() -> None:
    osm = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-7.919, 31.136]},
                "properties": {"id": "osm-1", "name": "Imlil", "population": 400},
            }
        ],
    }
    ai = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                # ~111m north of Imlil -> should be deduplicated (< 300m)
                "geometry": {"type": "Point", "coordinates": [-7.919, 31.137]},
                "properties": {"id": "gob-0001", "name": "Cluster 1", "population": 250},
            },
            {
                "type": "Feature",
                # ~11km away -> should be kept and tagged unmapped_in_osm=True
                "geometry": {"type": "Point", "coordinates": [-7.800, 31.200]},
                "properties": {"id": "gob-0002", "name": "Cluster 2", "population": 120},
            },
        ],
    }

    merged = merge_settlement_collections(osm, ai, dedup_radius_m=300.0)

    assert merged["type"] == "FeatureCollection"
    by_id = {f["properties"]["id"]: f for f in merged["features"]}
    assert set(by_id.keys()) == {"osm-1", "gob-0002"}
    assert by_id["gob-0002"]["properties"]["unmapped_in_osm"] is True
    assert "unmapped_in_osm" not in ai["features"][1]["properties"]

    with pytest.raises(ValueError, match="dedup_radius_m"):
        merge_settlement_collections(osm, ai, dedup_radius_m=0.0)
    with pytest.raises(ValueError, match="dedup_radius_m"):
        merge_settlement_collections(osm, ai, dedup_radius_m=True)  # type: ignore[arg-type]


def test_cli_merge_settlements_writes_merged_geojson(tmp_path: Path) -> None:
    osm_file = tmp_path / "osm.geojson"
    ai_file = tmp_path / "ai.geojson"
    out_file = tmp_path / "merged.geojson"
    osm_file.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [-7.919, 31.136]},
                        "properties": {"id": "osm-1", "name": "Imlil", "population": 400},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    ai_file.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [-7.800, 31.200]},
                        "properties": {"id": "gob-0002", "name": "Cluster 2", "population": 120},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    code = main(
        [
            "merge-settlements",
            "--osm",
            str(osm_file),
            "--ai",
            str(ai_file),
            "--out",
            str(out_file),
        ]
    )
    assert code == 0
    written = json.loads(out_file.read_text(encoding="utf-8"))
    assert len(written["features"]) == 2
    assert written["features"][1]["properties"]["unmapped_in_osm"] is True


def test_normalize_osm_settlements_caps_commune_level_population_outliers() -> None:
    raw = {
        "elements": [
            {
                "type": "node",
                "id": 2272925612,
                "lat": 31.462,
                "lon": -7.608,
                "tags": {"place": "village", "name": "Tidili Mesfioua", "population": "21706"},
            }
        ]
    }
    geojson = normalize_osm_settlements(raw)
    assert geojson["features"][0]["properties"]["population"] == 3000
