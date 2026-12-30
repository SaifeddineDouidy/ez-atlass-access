"""Command-line interface for fetching and exporting accessibility GeoJSON."""

import argparse
import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from ez_atlass_access.analyze import analyze_region
from ez_atlass_access.osm import (
    AL_HAOUZ,
    AZILAL,
    TAROUDANT,
    RegionConfig,
    default_overpass_transport,
    fetch_osm_geojson,
)
from ez_atlass_access.settlements import (
    fetch_settlements_geojson,
    merge_settlement_collections,
)
from ez_atlass_access.terrain import (
    copernicus_cog_elevation_transport,
    default_elevation_transport,
    enrich_settlements_with_slope,
)

REGIONS: dict[str, RegionConfig] = {
    "al-haouz": AL_HAOUZ,
    "taroudant": TAROUDANT,
    "azilal": AZILAL,
}


def _write_geojson(output_path: Path, geojson: dict[str, Any]) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(geojson, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )
    return output_path


def export_region_geojson(
    region: RegionConfig,
    output_path: Path,
    transport: Callable[[str], dict[str, Any]] = default_overpass_transport,
) -> Path:
    """Fetch OSM layers for a region and write them as a GeoJSON file."""
    geojson = fetch_osm_geojson(region, transport=transport)
    return _write_geojson(output_path, geojson)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ez-atlass-access",
        description="Rural infrastructure accessibility mapping toolkit for Morocco.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    fetch_parser = subparsers.add_parser("fetch", help="Fetch OSM layers for a region.")
    fetch_parser.add_argument(
        "--region",
        choices=sorted(REGIONS.keys()),
        default="al-haouz",
        help="Target region slug.",
    )
    fetch_parser.add_argument(
        "--out",
        type=Path,
        default=Path("web/data/al_haouz.geojson"),
        help="Output GeoJSON file path.",
    )

    settlements_parser = subparsers.add_parser(
        "fetch-settlements",
        help="Fetch rural settlements (douars) from OSM for a region.",
    )
    settlements_parser.add_argument(
        "--region",
        choices=sorted(REGIONS.keys()),
        default="al-haouz",
        help="Target region slug.",
    )
    settlements_parser.add_argument(
        "--out",
        type=Path,
        default=Path("web/data/settlements.geojson"),
        help="Output settlements GeoJSON file path.",
    )

    analyze_parser = subparsers.add_parser(
        "analyze",
        help="Score underserved douars and recommend buildable facility sites.",
    )
    analyze_parser.add_argument("--osm", type=Path, required=True, help="Input OSM GeoJSON path.")
    analyze_parser.add_argument(
        "--settlements", type=Path, required=True, help="Input settlements GeoJSON path."
    )
    analyze_parser.add_argument(
        "--category", choices=["school", "clinic"], default="school", help="Facility category."
    )
    analyze_parser.add_argument("--k", type=int, default=3, help="Number of sites to recommend.")
    analyze_parser.add_argument(
        "--max-minutes", type=float, default=45.0, help="Underserved walking-time threshold."
    )
    analyze_parser.add_argument(
        "--coverage-radius-km", type=float, default=5.0, help="Candidate site coverage radius."
    )
    analyze_parser.add_argument(
        "--season",
        choices=["summer", "winter"],
        default="summer",
        help="Season friction profile ('summer' or 'winter' High Atlas snow/pista mode).",
    )
    analyze_parser.add_argument(
        "--out",
        type=Path,
        default=Path("web/data/analysis.geojson"),
        help="Output analysis GeoJSON file path.",
    )

    terrain_parser = subparsers.add_parser(
        "enrich-terrain",
        help="Sample 30m DEM elevation and slope_deg for each settlement point.",
    )
    terrain_parser.add_argument(
        "--in",
        dest="input_path",
        type=Path,
        default=Path("web/data/settlements.geojson"),
        help="Input settlements GeoJSON file path.",
    )
    terrain_parser.add_argument(
        "--out",
        type=Path,
        default=Path("web/data/settlements.geojson"),
        help="Output enriched settlements GeoJSON file path.",
    )
    terrain_parser.add_argument(
        "--step-m",
        type=float,
        default=45.0,
        help="Stencil step distance in meters (default: 45m, ~1.5 Copernicus pixels).",
    )
    terrain_parser.add_argument(
        "--best-effort",
        action="store_true",
        help="Stop gracefully on HTTP 429/503 rate limits instead of failing.",
    )
    terrain_parser.add_argument(
        "--source",
        choices=["open-meteo", "copernicus"],
        default="open-meteo",
        help="Elevation source: 'open-meteo' (pure stdlib) or 'copernicus' (AWS 30m COG via rasterio).",
    )

    merge_parser = subparsers.add_parser(
        "merge-settlements",
        help="Merge OSM settlements with AI-detected satellite clusters (deduplicating near OSM).",
    )
    merge_parser.add_argument("--osm", type=Path, required=True, help="OSM settlements GeoJSON path.")
    merge_parser.add_argument("--ai", type=Path, required=True, help="AI satellite settlements GeoJSON path.")
    merge_parser.add_argument(
        "--out",
        type=Path,
        default=Path("web/data/settlements.geojson"),
        help="Output merged settlements GeoJSON path.",
    )
    merge_parser.add_argument(
        "--dedup-radius-m",
        type=float,
        default=300.0,
        help="Deduplication radius in meters around existing OSM settlements.",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    transport: Callable[[str], dict[str, Any]] = default_overpass_transport,
    elevation_transport: Callable[[list[tuple[float, float]]], list[float]] = default_elevation_transport,
) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "fetch":
        region = REGIONS[args.region]
        written = export_region_geojson(region, args.out, transport=transport)
        print(f"Wrote {written}")
        return 0
    if args.command == "fetch-settlements":
        region = REGIONS[args.region]
        geojson = fetch_settlements_geojson(region, transport=transport)
        written = _write_geojson(args.out, geojson)
        print(f"Wrote {written}")
        return 0
    if args.command == "analyze":
        osm_geojson = json.loads(args.osm.read_text(encoding="utf-8"))
        settlements_geojson = json.loads(args.settlements.read_text(encoding="utf-8"))
        result = analyze_region(
            osm_geojson,
            settlements_geojson,
            category=args.category,
            k=args.k,
            max_minutes=args.max_minutes,
            coverage_radius_km=args.coverage_radius_km,
            season=args.season,
        )
        written = _write_geojson(args.out, result)
        print(f"Wrote {written}")
        return 0
    if args.command == "enrich-terrain":
        settlements_geojson = json.loads(args.input_path.read_text(encoding="utf-8"))
        chosen_transport = (
            copernicus_cog_elevation_transport
            if (args.source == "copernicus" and elevation_transport is default_elevation_transport)
            else elevation_transport
        )
        delay = 0.35 if chosen_transport is default_elevation_transport else 0.0
        enriched = enrich_settlements_with_slope(
            settlements_geojson,
            elevation_transport=chosen_transport,
            step_m=args.step_m,
            batch_delay_s=delay,
            best_effort=args.best_effort,
        )
        written = _write_geojson(args.out, enriched)
        print(f"Wrote {written}")
        return 0
    if args.command == "merge-settlements":
        osm_geojson = json.loads(args.osm.read_text(encoding="utf-8"))
        ai_geojson = json.loads(args.ai.read_text(encoding="utf-8"))
        merged = merge_settlement_collections(
            osm_geojson,
            ai_geojson,
            dedup_radius_m=args.dedup_radius_m,
        )
        written = _write_geojson(args.out, merged)
        print(f"Wrote {written}")
        return 0
    return 1
