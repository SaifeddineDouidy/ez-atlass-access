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

## Trade-offs & Future Upgrades
- **Why deterministic first?** Zero external weather API dependencies, 100% reproducible in CI/GitHub Pages, and immediately understandable by citizens and planners.
- **How contributors can extend it (v0.3+):**
  1. Replace the static `1,800 m` snowline with a live **Sentinel-2 NDSI snow-cover mask** (`(B03 - B11) / (B03 + B11) > 0.4`) or **Sentinel-1 SAR** cloud-penetrating blockage layer in `notebooks/`.
  2. Apply **Tobler's hiking function** over actual OSM road graphs (`GOSTnets` / `NetworkX`) instead of Haversine × seasonal multiplier.
