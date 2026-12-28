import json
from pathlib import Path

import pytest

from ez_atlass_access.cli import export_region_geojson, main
from ez_atlass_access.osm import AL_HAOUZ


def _fake_transport(_query: str) -> dict:
    return {
        "elements": [
            {
                "type": "node",
                "id": 701,
                "lat": 31.23,
                "lon": -7.91,
                "tags": {"amenity": "school", "name": "Ecole Imlil"},
            }
        ]
    }


def test_export_region_geojson_writes_valid_feature_collection(tmp_path: Path) -> None:
    out_file = tmp_path / "nested" / "al_haouz.geojson"

    written = export_region_geojson(AL_HAOUZ, out_file, transport=_fake_transport)

    assert written == out_file
    assert out_file.exists()
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) == 1
    assert data["features"][0]["properties"]["category"] == "school"


def test_cli_fetch_writes_geojson_and_rejects_unknown_region(tmp_path: Path) -> None:
    out_file = tmp_path / "out.geojson"

    exit_code = main(
        ["fetch", "--region", "al-haouz", "--out", str(out_file)],
        transport=_fake_transport,
    )
    assert exit_code == 0
    assert json.loads(out_file.read_text(encoding="utf-8"))["type"] == "FeatureCollection"

    with pytest.raises(SystemExit):
        main(["fetch", "--region", "unknown-province", "--out", str(out_file)])
