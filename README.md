<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="web/assets/e2a-logo-dark.png" />
    <source media="(prefers-color-scheme: light)" srcset="web/assets/e2a-logo.png" />
    <img src="web/assets/e2a-logo.png" alt="E2A" width="380" />
  </picture>
</p>

# ez-atlas-access (E2A)

[![Live Map](https://img.shields.io/badge/Live_Map-Al_Haouz-16a34a?style=flat-square)](https://saifeddinedouidy.github.io/ez-atlass-access/)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/SaifeddineDouidy/ez-atlass-access/blob/main/notebooks/al_haouz_satellite_gaps.ipynb)

Open-source geospatial & AI awareness toolkit for mapping rural infrastructure accessibility gaps in Morocco — starting with **Al Haouz** (High Atlas).

## Why This Exists
Across rural Morocco, many mountain *douars* still face long walks to primary schools, distant clinics, and unpaved *pistas* cut off by winter rains. This project shows how **anyone**—citizens, students, NGOs, and local planners—can combine **free open satellite data + AI** to turn invisible civil-planning gaps into an interactive, reproducible map.

## What's Under the Hood
- **OSM Infrastructure & Settlements (`src/ez_atlass_access/osm.py`, `settlements.py`)**: Pure-stdlib Python Overpass client with automatic mirror fallback (`overpass-api.de` → `overpass.kumi.systems`).
- **30m Copernicus DEM Slope Sampling (`terrain.py`)**: Samples a 4-neighbor `±30m` elevation stencil per *douar* to compute real terrain slope (`slope_deg`) so site recommendations never place pins on steep cliffs (`> 15°`) or flash-flood *oueds* (`< 50m`).
- **Access-Gap & Site Placement Solver (`access.py`, `analyze.py`)**: Terrain-adjusted walking time (`terrain_factor = 1.35`) + greedy max-coverage placement weighted by slope and road proximity.
- **Google/Microsoft Open Buildings Clustering (`notebooks/al_haouz_satellite_gaps.ipynb`)**: Streams Morocco's GeoParquet footprints on Google Colab (76,523 Al Haouz buildings clustered into *douars* in ~44s) to catch remote hamlets missing from OpenStreetMap.
- **Zero-Build Interactive Map (`web/index.html`)**: Static MapLibre GL JS viewer deployed automatically via GitHub Pages.

## Quickstart
```bash
uv sync --dev
uv run pytest
uv run ruff check .

# 1. Fetch Al Haouz OSM layers & rural douars
uv run ez-atlass-access fetch --region al-haouz --out web/data/al_haouz.geojson
uv run ez-atlass-access fetch-settlements --region al-haouz --out web/data/settlements.geojson

# 2. Sample 30m DEM terrain slopes & run accessibility analysis
uv run ez-atlass-access enrich-terrain --in web/data/settlements.geojson --out web/data/settlements.geojson --best-effort
uv run ez-atlass-access analyze \
  --osm web/data/al_haouz.geojson \
  --settlements web/data/settlements.geojson \
  --category school \
  --k 5 \
  --out web/data/analysis.geojson

# 3. Preview the interactive map locally
python -m http.server 8000 --directory web
```

## Add Your Own Province (10-Minute PR)
Want to map **Taroudant**, **Azilal**, **Chefchaouen**, or **Tinghir**?
1. Add a `RegionConfig(slug, name, south, west, north, east)` in `src/ez_atlass_access/osm.py`.
2. Register it in `REGIONS` in `src/ez_atlass_access/cli.py`.
3. Add a unit test, run `uv run pytest && uv run ruff check .`, and open a Pull Request!

## Contribute & Engineering Methodology
We welcome PRs from Moroccan developers, GIS analysts, students, journalists, and volunteer mappers! See [CONTRIBUTING.md](CONTRIBUTING.md) and our [Issue](.github/ISSUE_TEMPLATE/) & [PR](.github/PULL_REQUEST_TEMPLATE.md) templates to get started.

**How we build E2A:**
1. **Empirical Research First (`docs/research/`):** Before adding a formula or UI change, we measure against real Al Haouz data and primary sources (WHO AccessMod, World Bank RAI, HCP Morocco, Copernicus DEM).
2. **Document Every Decision (`docs/adr/`):** Non-obvious modeling choices (terrain factors, `15°` slope limits, `1,800 m` winter snowline, manpower ratios) are recorded in Architecture Decision Records so anyone can audit or challenge them.
3. **Strict TDD + Two-Axis Code Review:** Every new feature starts by defining clean public seams and failing tests (`uv run pytest`), stays lint-clean (`uv run ruff check .`), and is reviewed along both **Standards** (safety, typing, strict JSON, XSS) and **Spec** fidelity before merging.
4. **Zero Paid Infrastructure:** Core Python CLI uses pure stdlib (with optional `rasterio` for 30m Copernicus COG tiles); heavy satellite/AI workloads live in free Google Colab notebooks (`notebooks/`), and the interactive map deploys statically to GitHub Pages.

See [CONTEXT.md](CONTEXT.md) for the full domain glossary and project invariants.
