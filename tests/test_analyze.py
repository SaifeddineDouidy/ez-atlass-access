import json
from pathlib import Path

from ez_atlass_access.analyze import analyze_region
from ez_atlass_access.cli import main


def _sample_osm_geojson() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-7.91, 31.23]},
                "properties": {"osm_id": 1, "category": "school", "name": "Ecole Imlil"},
            }
        ],
    }


def _sample_settlements_geojson() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-7.91, 31.232]},
                "properties": {"id": "d-near", "name": "Douar Near", "population": 100},
            },
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-7.75, 31.35]},
                "properties": {
                    "id": "d-far",
                    "name": "Douar Far",
                    "population": 350,
                    "slope_deg": 4.0,
                    "oued_distance_m": 120.0,
                    "road_distance_km": 1.0,
                },
            },
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-7.60, 31.40]},
                "properties": {
                    "id": "d-peak",
                    "name": "Douar Peak",
                    "population": 500,
                    "slope_deg": 30.0,
                    "oued_distance_m": 200.0,
                },
            },
        ],
    }


def test_analyze_region_outputs_underserved_douars_and_buildable_sites() -> None:
    result = analyze_region(
        _sample_osm_geojson(),
        _sample_settlements_geojson(),
        category="school",
        k=2,
        max_minutes=45.0,
        coverage_radius_km=5.0,
    )

    assert result["type"] == "FeatureCollection"
    underserved = [
        f for f in result["features"] if f["properties"]["category"] == "underserved_douar"
    ]
    recommended = [
        f for f in result["features"] if f["properties"]["category"] == "recommended_site"
    ]

    assert {f["properties"]["id"] for f in underserved} == {"d-far", "d-peak"}
    assert [f["properties"]["candidate_id"] for f in recommended] == ["d-far"]
    assert recommended[0]["properties"]["covered_population"] == 350


def test_cli_analyze_reads_inputs_and_writes_analysis_geojson(tmp_path: Path) -> None:
    osm_path = tmp_path / "al_haouz.geojson"
    settlements_path = tmp_path / "settlements.geojson"
    out_path = tmp_path / "analysis.geojson"
    osm_path.write_text(json.dumps(_sample_osm_geojson()), encoding="utf-8")
    settlements_path.write_text(json.dumps(_sample_settlements_geojson()), encoding="utf-8")

    exit_code = main(
        [
            "analyze",
            "--osm",
            str(osm_path),
            "--settlements",
            str(settlements_path),
            "--category",
            "school",
            "--k",
            "2",
            "--out",
            str(out_path),
        ]
    )

    assert exit_code == 0
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written["type"] == "FeatureCollection"
    categories = {f["properties"]["category"] for f in written["features"]}
    assert categories == {"underserved_douar", "recommended_site"}


def test_analyze_region_emits_strict_json_when_no_facilities_exist() -> None:
    empty_osm = {"type": "FeatureCollection", "features": []}
    result = analyze_region(empty_osm, settlements=_sample_settlements_geojson(), category="clinic")

    # Strict JSON (no Infinity/NaN) so browsers can parse via fetch().json()
    serialized = json.dumps(result, allow_nan=False)
    parsed = json.loads(serialized)
    underserved = [
        f for f in parsed["features"] if f["properties"]["category"] == "underserved_douar"
    ]
    assert len(underserved) == 3
    assert underserved[0]["properties"]["distance_km"] is None
    assert underserved[0]["properties"]["travel_minutes"] is None


def test_cli_analyze_supports_winter_season(tmp_path: Path) -> None:
    osm_path = tmp_path / "al_haouz.geojson"
    settlements_path = tmp_path / "settlements.geojson"
    out_path = tmp_path / "analysis_winter.geojson"
    osm_path.write_text(json.dumps(_sample_osm_geojson()), encoding="utf-8")
    settlements_path.write_text(json.dumps(_sample_settlements_geojson()), encoding="utf-8")

    code = main(
        [
            "analyze",
            "--osm",
            str(osm_path),
            "--settlements",
            str(settlements_path),
            "--season",
            "winter",
            "--out",
            str(out_path),
        ]
    )
    assert code == 0
    written = json.loads(out_path.read_text(encoding="utf-8"))
    underserved = [
        f for f in written["features"] if f["properties"]["category"] == "underserved_douar"
    ]
    assert underserved
    assert all(f["properties"]["season"] == "winter" for f in underserved)
