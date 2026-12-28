# CONTEXT.md — ez-atlass-access

## Domain Glossary
- **Douar:** Rural village or dispersed settlement cluster in Morocco.
- **Pista:** Unpaved rural track/road, often seasonal or impassable in winter/flooding.
- **DEM (Digital Elevation Model):** 30m terrain elevation grid (Copernicus DEM / SRTM) used to model slope and real walking/driving speed over mountain terrain.
- **Isochrone:** Area reachable from a facility (school, clinic) within a given travel-time threshold (e.g., 30 min on foot, 60 min by vehicle).
- **Access Gap:** A populated settlement falling outside the target travel-time threshold for a given service.
- **Location-Allocation:** Optimization problem selecting *k* candidate coordinates that maximize newly covered population while respecting terrain constraints (slope, flood-prone wadis).

## Engineering Principles
1. **TDD First:** Every new feature or bug fix starts with failing tests (`pytest`).
2. **Mandatory Code Review:** Run two-axis `code-review` (Standards + Spec) on every feature before merging/committing.
3. **Zero Paid Infrastructure:** Core pipeline runs locally / in CI on free open data; static web map deploys to GitHub Pages.
4. **Colab GPU Separation:** Heavy satellite ML workloads live in `notebooks/` and emit standardized GeoJSON/Parquet artifacts consumed by the Python pipeline.
5. **Document the "Why":** Record every non-obvious architectural or modeling decision in `docs/adr/`.

## Data Sources (All Free & Open)
- **Buildings:** Google Open Buildings
- **Population:** WorldPop
- **Terrain:** Copernicus DEM (30m) / SRTM
- **Facilities & Roads:** OpenStreetMap (OSM) + Moroccan public datasets (HCP / Ministries where available)
- **Satellite Imagery:** Sentinel-2 (via Planetary Computer / Google Earth Engine)
