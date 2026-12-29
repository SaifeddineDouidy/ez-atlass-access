# ADR 0003 — High Atlas Winter Isolation Mode (`--season winter`)

- **Status:** Accepted
- **Date:** 2026-12-29
- **Context:** In Morocco's High Atlas (Al Haouz, Azilal, Taroudant), rural accessibility changes dramatically between summer and winter (November–March). Heavy snowfalls above ~1,800 m, mud/ice on unpaved *pistas*, and flash-flooding *oueds* routinely sever mountain *douars* from schools and clinics (see `docs/research/high-atlas-winter-and-open-source-positioning.md`). Modeling only dry-season access understates true isolation.

## Decision
Add a deterministic, transparent `--season` parameter (`"summer"` default, `"winter"` High Atlas mode) to `score_settlement_access`, `analyze_region`, the CLI, and the interactive GitHub Pages map:

| Parameter | Summer (default) | Winter (Nov–Mar) | Rationale |
| :--- | :---: | :---: | :--- |
| Base terrain factor | `1.35` | `1.85` | Mud, ice, and detours on unpaved *pistas* (~37% slower than dry-season walking). |
| Snowline threshold | n/a | `elevation_m >= 1800 m` | Typical High Atlas winter snow-persistence altitude (Copernicus / Atlas hydrology). |
| High-altitude snow multiplier | `1.0×` | `1.35×` (total `2.50×`) | Deep snow & blocked foot/mule tracks above 1,800 m; flags `winter_snow_risk = true`. |
| Walking speed baseline | `4.0 km/h` | `4.0 km/h` | Kept constant so seasonal differences are isolated cleanly in the terrain multiplier. |

## Sentinel-2 L2A NDSI Integration (Implemented)
- `score_settlement_access(..., season="winter")` checks for satellite-observed `sentinel_ndsi` (`> 0.4`) or `snow_covered` first (`snow_source="sentinel2_ndsi"`), and automatically falls back to the `1,800 m` elevation snowline (`snow_source="elevation_baseline"`) when satellite data is absent.
- `notebooks/al_haouz_sentinel2_winter_snow.ipynb` queries free winter **Sentinel-2 L2A** scenes over Al Haouz via Microsoft Planetary Computer STAC, computes `NDSI = (B03 - B11) / (B03 + B11)`, and exports `settlements_sentinel_snow.geojson`.

## Trade-offs & Future Upgrades
- **Why deterministic fallback?** Zero external weather API dependencies in CI/GitHub Pages, 100% reproducible, and seamlessly upgraded whenever Sentinel-2 NDSI observations are attached.
- **How contributors can extend it (v0.3+):**
  1. Add **Sentinel-1 SAR** cloud-penetrating radar backscatter/coherence for storm & landslide detection.
  2. Apply **Tobler's hiking function** over actual OSM road graphs (`GOSTnets` / `NetworkX`) instead of Haversine × seasonal multiplier.
