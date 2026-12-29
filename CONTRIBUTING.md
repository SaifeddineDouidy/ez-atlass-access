# Contributing to E2A (`ez-atlas-access`)

Thank you for helping make rural infrastructure gaps in Morocco visible with free, open data and AI!

## Good First Issues (Pick Any Track)

1. **Add Your Moroccan Province (10-Minute PR)**
   - Add a `RegionConfig(name, south, west, north, east)` in `src/ez_atlass_access/osm.py` (e.g., Chefchaouen, Tinghir, Chichaoua, Ouarzazate, Midelt, Errachidia).
   - Register the slug in `REGIONS` in `src/ez_atlass_access/cli.py`.
   - Add a unit test in `tests/test_osm_ingest.py` and run `uv run pytest && uv run ruff check .`.

2. **Improve OpenStreetMap Ground Truth (No Coding Required)**
   - Spot a missing school, clinic, or *douar* on the [live E2A map](https://saifeddinedouidy.github.io/ez-atlass-access/)?
   - Map it on [OpenStreetMap.org](https://www.openstreetmap.org/) — E2A's GitHub Pages pipeline will automatically pick up your edits!

3. **Satellite & GIS Research (Colab Notebooks)**
   - **Sentinel-1 SAR** cloud-penetrating winter landslide/flood detection in `notebooks/`.
   - **Tobler's Hiking Function** or **GOSTnets/NetworkX** road-graph routing to replace v0.1 straight-line × terrain factor.
   - **Solar Mini-Grid & Water Access** pluggable layers.

## Engineering Workflow
- Read [CONTEXT.md](CONTEXT.md) and `docs/adr/` before modifying core scoring logic.
- Keep the core Python package (`src/ez_atlass_access/`) lightweight and CPU-friendly; heavy ML/raster workloads belong in `notebooks/` or optional extras (`uv run --with rasterio ...`).
- Every PR must pass:
  ```bash
  uv sync --dev
  uv run pytest
  uv run ruff check .
  ```
