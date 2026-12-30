"""Tests for 30m DEM terrain slope sampling."""

import json
from pathlib import Path

import pytest

from ez_atlass_access.cli import main
from ez_atlass_access.terrain import (
    compute_slope_deg,
    copernicus_cog_elevation_transport,
    copernicus_tile_url,
    enrich_settlements_with_slope,
)


def test_compute_slope_deg_flat_and_45_degree_ramps():
    assert compute_slope_deg(1000.0, 1000.0, 1000.0, 1000.0, step_m=30.0) == pytest.approx(0.0)
    # Rise of 60m over 60m horizontal run (2 * 30m) => atan(1) = 45 degrees
    assert compute_slope_deg(1000.0, 1000.0, 1030.0, 970.0, step_m=30.0) == pytest.approx(45.0)
    with pytest.raises(ValueError, match="step_m"):
        compute_slope_deg(1000.0, 1000.0, 1000.0, 1000.0, step_m=0.0)


def test_enrich_settlements_with_slope_attaches_elevation_and_slope_without_mutating():
    settlements = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-7.95, 31.25]},
                "properties": {"id": "d1", "name": "Douar Flat", "population": 200},
            },
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-7.90, 31.20]},
                "properties": {"id": "d2", "name": "Douar Steep", "population": 150},
            },
        ],
    }

    calls: list[list[tuple[float, float]]] = []

    def fake_transport(points: list[tuple[float, float]]) -> list[float]:
        calls.append(points)
        # 5 points per settlement: center, N, S, E, W
        # d1: flat at 1200m; d2: 45-degree east-west ramp centered at 1800m
        return [
            1200.0, 1200.0, 1200.0, 1200.0, 1200.0,
            1800.0, 1800.0, 1800.0, 1830.0, 1770.0,
        ]

    enriched = enrich_settlements_with_slope(
        settlements,
        elevation_transport=fake_transport,
        step_m=30.0,
    )

    assert len(calls) == 1
    assert len(calls[0]) == 10
    assert enriched["type"] == "FeatureCollection"
    f1, f2 = enriched["features"]
    assert f1["properties"]["elevation_m"] == pytest.approx(1200.0)
    assert f1["properties"]["slope_deg"] == pytest.approx(0.0)
    assert f2["properties"]["elevation_m"] == pytest.approx(1800.0)
    assert f2["properties"]["slope_deg"] == pytest.approx(45.0)
    # Input is not mutated
    assert "slope_deg" not in settlements["features"][0]["properties"]


def test_cli_enrich_terrain_writes_slope_geojson(tmp_path: Path):
    in_file = tmp_path / "settlements.geojson"
    out_file = tmp_path / "enriched.geojson"
    in_file.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [-7.95, 31.25]},
                        "properties": {"id": "d1", "name": "Douar A"},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def fake_elevation_transport(points: list[tuple[float, float]]) -> list[float]:
        assert len(points) == 5
        return [1500.0, 1500.0, 1500.0, 1530.0, 1470.0]

    code = main(
        ["enrich-terrain", "--in", str(in_file), "--out", str(out_file), "--step-m", "30"],
        elevation_transport=fake_elevation_transport,
    )

    assert code == 0
    written = json.loads(out_file.read_text(encoding="utf-8"))
    props = written["features"][0]["properties"]
    assert props["elevation_m"] == pytest.approx(1500.0)
    assert props["slope_deg"] == pytest.approx(45.0)


def test_enrich_settlements_batches_over_20_points_and_rejects_bad_values():
    features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [-7.9 + i * 0.001, 31.2]},
            "properties": {"id": f"d{i}"},
        }
        for i in range(25)
    ]
    batch_sizes: list[int] = []

    def fake_transport(points: list[tuple[float, float]]) -> list[float]:
        batch_sizes.append(len(points))
        return [1000.0] * len(points)

    enriched = enrich_settlements_with_slope(
        {"type": "FeatureCollection", "features": features},
        elevation_transport=fake_transport,
    )
    assert batch_sizes == [100, 25]
    assert len(enriched["features"]) == 25

    with pytest.raises(ValueError, match="step_m"):
        compute_slope_deg(1000.0, 1000.0, 1000.0, 1000.0, step_m=True)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="elev_c"):
        enrich_settlements_with_slope(
            {"type": "FeatureCollection", "features": features[:1]},
            elevation_transport=lambda pts: [float("nan"), 1000.0, 1000.0, 1000.0, 1000.0],
        )


def test_enriched_steep_settlement_is_excluded_by_analyze_region():
    from ez_atlass_access.analyze import analyze_region

    settlements = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-7.95, 31.25]},
                "properties": {"id": "flat", "name": "Flat Valley", "population": 200},
            },
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-7.90, 31.20]},
                "properties": {"id": "cliff", "name": "Steep Cliff", "population": 500},
            },
        ],
    }
    enriched = enrich_settlements_with_slope(
        settlements,
        elevation_transport=lambda pts: [
            1200.0, 1200.0, 1200.0, 1200.0, 1200.0,
            2000.0, 2000.0, 2000.0, 2030.0, 1970.0,
        ],
    )
    result = analyze_region({"type": "FeatureCollection", "features": []}, enriched, k=2)
    rec_ids = [
        f["properties"]["candidate_id"]
        for f in result["features"]
        if f["properties"]["category"] == "recommended_site"
    ]
    assert rec_ids == ["flat"]


def test_enrich_settlements_best_effort_survives_network_timeout():
    import urllib.error

    features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [-7.9 + i * 0.001, 31.2]},
            "properties": {"id": f"d{i}"},
        }
        for i in range(25)
    ]
    calls = 0

    def flaky_transport(points: list[tuple[float, float]]) -> list[float]:
        nonlocal calls
        calls += 1
        if calls == 1:
            return [1200.0] * len(points)
        raise urllib.error.URLError(TimeoutError("handshake timed out"))

    enriched = enrich_settlements_with_slope(
        {"type": "FeatureCollection", "features": features},
        elevation_transport=flaky_transport,
        best_effort=True,
    )
    assert len(enriched["features"]) == 25
    assert enriched["features"][0]["properties"]["elevation_m"] == pytest.approx(1200.0)
    assert "elevation_m" not in enriched["features"][20]["properties"]


def test_copernicus_tile_url_formats_atlas_coordinates_correctly():
    # Al Haouz: lat=31.25 -> N31, lon=-7.95 -> floor(-7.95) = -8 -> W008
    url = copernicus_tile_url(31.25, -7.95)
    assert url == (
        "https://copernicus-dem-30m.s3.amazonaws.com/"
        "Copernicus_DSM_COG_10_N31_00_W008_00_DEM/"
        "Copernicus_DSM_COG_10_N31_00_W008_00_DEM.tif"
    )
    # Southern / Eastern hemisphere check
    assert "S04_00_E012_00_DEM" in copernicus_tile_url(-3.2, 12.7)
    assert copernicus_cog_elevation_transport([]) == []


def test_cli_enrich_terrain_accepts_copernicus_source_flag(tmp_path: Path):
    in_file = tmp_path / "settlements.geojson"
    out_file = tmp_path / "enriched.geojson"
    in_file.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [-7.919, 31.136]},
                        "properties": {"id": "imlil"},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    code = main(
        ["enrich-terrain", "--in", str(in_file), "--out", str(out_file), "--source", "copernicus"],
        elevation_transport=lambda pts: [1736.0] * len(pts),
    )
    assert code == 0
    written = json.loads(out_file.read_text(encoding="utf-8"))
    assert written["features"][0]["properties"]["elevation_m"] == pytest.approx(1736.0)
