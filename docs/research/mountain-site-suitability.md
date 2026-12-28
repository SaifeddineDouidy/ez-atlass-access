# Research: Mountainous Site Suitability & Rural Accessibility Standards (Al Haouz)

This note captures engineering and GIS standards for **where schools, clinics, and rural roads (*pistas*) can realistically be built** in mountainous regions like Morocco's High Atlas, so `ez-atlass-access` never recommends unbuildable peaks, cliffs, or flash-flood *oueds*.

## 1. Hard Constraint Masks (Where You CANNOT Build)
Before running location-allocation, candidate pixels/coordinates must pass a **Boolean suitability mask** derived from a 30m DEM (Copernicus DEM / SRTM) and hydrology layers:

| Constraint | Threshold | Rationale |
| :--- | :--- | :--- |
| **Building site slope** (schools/clinics) | **Exclude > 15°** (ideal: **0°–5°**; moderate with terracing: **5°–15°**) | >15° carries high landslide risk, expensive retaining walls/grading, and poor accessibility. |
| **Road / *pista* max gradient** | **8%–10% standard** (up to **12%** on short mountain stretches) | >10–12% on unpaved/gravel surfaces causes severe storm erosion and impassability for 2WD rural transport. |
| **Hydrology / *oued* flood buffer** | **Exclude 30–50m** from minor streams; **100m+** from major *oueds*/floodplains | High Atlas gorges experience rapid flash floods and debris flows; use **HAND** (Height Above Nearest Drainage) to catch deceptively flat valley bottoms. |
| **Protected / water / cliff land cover** | Exclude water bodies, bare rock cliffs, protected forests | Derived from ESA WorldCover / Sentinel-2 land cover. |

## 2. Accessibility Benchmarks
- **World Bank Rural Access Index (RAI):** Percentage of rural population living within **2 km (~20–30 min walk)** of an **all-season road** (motorable year-round; seasonal dirt *pistas* blocked by storms/floods do not qualify).
- **WHO AccessMod (Healthcare & Essential Services):**
  - Uses **anisotropic (directional) travel time** via **Tobler's Hiking Function** on a 30m DEM friction surface (uphill vs. downhill speed differs sharply above 10°–15° slope).
  - Standard rural access thresholds: **30–45 min on foot** (primary schools) and **60 min** (rural clinics/hospitals).

## 3. Recommended Two-Stage Scoring Pipeline for `ez-atlass-access`
1. **Stage 1 — Filter Candidates (Buildability Mask):**
   - Reject any candidate point with DEM slope > 15°, inside a 50–100m *oued* flood buffer, or unreachable by a <12% gradient spur from an existing road/*pista*.
2. **Stage 2 — Score & Optimize (Weighted Suitability + Max Coverage):**
   - Score each viable candidate by combining:
     - **Newly covered underserved population** (highest weight)
     - **Terrain gentleness** (0°–5° scores higher than 5°–15°)
     - **Road connectivity cost** (distance to nearest all-season road or upgradeable *pista*)
   - Run greedy maximum-coverage (or AccessMod-style location-allocation) **only over viable candidates**.

## Primary Sources
- World Health Organization (WHO) — *AccessMod 5* (anisotropic friction surfaces, Tobler's Hiking Function, scaling-up optimization): https://www.accessmod.org / https://www.who.int
- World Bank — *Rural Access Index (RAI)* (2 km all-season road standard, Morocco PNRR rural roads): https://www.worldbank.org
- GIS Multi-Criteria Decision Analysis (MCDA) & HAND flash-flood hazard modeling for mountainous infrastructure siting (MDPI / Copernicus DEM 30m standards).
