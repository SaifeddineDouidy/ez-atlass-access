# ez-atlass-access

Open-source geospatial & AI toolkit for mapping rural infrastructure accessibility gaps in Morocco — starting with **Al Haouz** (High Atlas).

## Mission
Identify underserved rural settlements (*douars*), measure real terrain-adjusted travel times to essential services, and compute optimal placement for new infrastructure using free, open satellite and geospatial data.

## Pilot Scope (v0.1 — Al Haouz)
- **Domain Layers:**
  - Primary schools & education access
  - Rural clinics & hospitals (healthcare access)
  - Unpaved roads (*pistas*) & connectivity gaps
  - Water / electricity / solar mini-grid suitability (pluggable layer)
- **Architecture:**
  - `src/ez_atlass_access/` — Python geospatial pipeline (ingest → terrain/travel-time → gap & placement solver → GeoJSON/PMTiles export)
  - `web/` — Static MapLibre GL JS interactive map (hosted free on GitHub Pages)
  - `notebooks/` — Google Colab GPU notebooks for heavy satellite vision workloads (e.g., Sentinel-2 road/building gap detection)

## Quickstart
```bash
uv sync --dev
uv run pytest
uv run ruff check .

# Fetch Al Haouz OSM layers + douars and run accessibility analysis
uv run ez-atlass-access fetch --region al-haouz --out web/data/al_haouz.geojson
uv run ez-atlass-access fetch-settlements --region al-haouz --out web/data/settlements.geojson
uv run ez-atlass-access analyze --osm web/data/al_haouz.geojson --settlements web/data/settlements.geojson --category school --k 5 --out web/data/analysis.geojson

# Preview the interactive MapLibre map locally
python -m http.server 8000 --directory web
```

## Contributing & Engineering Standards
See [CONTEXT.md](CONTEXT.md) for the domain model, architecture decisions (`docs/adr/`), and our TDD + code-review workflow.
