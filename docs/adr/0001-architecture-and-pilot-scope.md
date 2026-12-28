# ADR-0001: Architecture & v0.1 Pilot Scope

- **Status:** Accepted
- **Date:** 2026-12-28

## Context
Rural regions of Morocco face significant accessibility gaps for schools, healthcare, roads, and utilities. We want to build an open-source, reproducible geospatial project that raises awareness and provides actionable site-suitability data without requiring paid cloud hosting or proprietary satellite imagery.

## Decision
1. **Pilot Region:** Start with **Al Haouz** (High Atlas) to validate the pipeline on challenging mountainous terrain where straight-line distance is misleading.
2. **Core Stack:** Use a **Python geospatial pipeline** (`uv`, `pytest`, `ruff`) that outputs static **GeoJSON / PMTiles** consumed by a **static MapLibre GL JS** web map hosted on GitHub Pages.
3. **Pluggable Domain Layers:** Build a shared terrain + settlement + routing core so Schools, Clinics, Roads (*pistas*), and Water/Solar suitability share the same base grid.
4. **Heavy ML on Google Colab GPUs:** Keep the core pipeline CPU-friendly; isolate satellite vision models (e.g., Sentinel-2 road/building gap detection) in `notebooks/` for Colab GPU execution.

## Consequences
- **Positive:** $0 hosting cost, easy for open-source contributors to run locally, clean separation between deterministic GIS logic and GPU ML experiments.
- **Trade-off:** Large raw rasters and OSM extracts stay out of git (`data/raw/` is gitignored) and are fetched via reproducible ingestion scripts.
