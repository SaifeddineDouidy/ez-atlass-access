# ADR-0002: v0.1 Terrain Factor & Greedy Max-Coverage Placement

- **Status:** Accepted
- **Date:** 2026-12-28

## Context
Modeling rural accessibility in Al Haouz ultimately requires 30m Copernicus DEM slope rasters and road/pista network routing. However, before pulling multi-hundred-MB rasters, we need a fast, zero-dependency scoring and placement baseline that runs in milliseconds in unit tests and CI.

## Decision
1. **Terrain Multiplier (`terrain_factor = 1.35`):** Approximate mountain walking detour/slope penalty by multiplying straight-line Haversine distance by `1.35` at `4.0 km/h` walking speed.
2. **Greedy Maximum-Coverage (`select_optimal_sites`):** Select *k* candidate settlement coordinates iteratively to maximize newly covered population within `coverage_radius_km`, without double-counting already-covered *douars*.

## Consequences
- **Positive:** Zero external GIS binary dependencies (`rasterio`/`gdal`) for v0.1, deterministic tests, clear baseline to benchmark future DEM/routing improvements against.
- **Trade-off:** Does not yet account for seasonal wadi barriers, steep-slope exclusion masks, or road-network detours (planned for v0.2).
