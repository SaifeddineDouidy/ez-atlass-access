# High Atlas Winter Isolation & Open-Source Positioning — Research Notes

Primary-source findings on Morocco's High Atlas rural accessibility reality, winter isolation edge cases, and how global open-source GIS ecosystems (World Bank GOSTnets, WHO AccessMod, HOTOSM, Sentinel-1/2) attract contributors.

## 1. High Atlas Reality & Winter Edge Cases
- **Seasonal Snow & Flood Cutoffs (Nov–March):** High-altitude *douars* in Al Haouz, Azilal, and Taroudant face recurring snowfalls, landslides, and flash-flooding *oueds* that sever unpaved *pistas*, cutting off heating fuel, food, and emergency care (Copernicus / World Bank).
- **Post-2023 Earthquake Multiplier:** Following the September 2023 Al Haouz earthquake, damaged mountain roads and temporary housing make winter isolation significantly more acute (World Bank / EIB).
- **HCP Morocco Service Disparities:** ~25% of rural Moroccans live >10 km from a health facility; while primary schools are closer, middle/high school distance and winter weather sharply reduce attendance—especially for rural girls (HCP Morocco / World Bank).
- **Modeling Edge Case for E2A:** A road or *pista* that is passable in summer can be impassable for weeks in winter. Future v0.3+ models should apply a **seasonal friction multiplier** (e.g., halving unpaved *pista* speed in winter) or intersect roads with **Sentinel-2 NDSI snow cover** (`(B03 - B11) / (B03 + B11) > 0.4`) and **Sentinel-1 SAR** (cloud-penetrating radar for winter storms & landslides).

## 2. How Global Open-Source Civic GIS Projects Grow
Benchmarking **World Bank GOSTnets**, **WHO AccessMod**, **HOTOSM**, and **SDSN Rural Access Index (`sdsna/rai`)**:
- **Specific Pilot, General Engine:** Successful civic-tech repos anchor on one urgent, concrete region (here: **Al Haouz**) while keeping the core pipeline region-agnostic (`RegionConfig`) so contributors can add their own province in a 10-minute PR.
- **4 Contributor Personas:**
  1. **Citizens / Journalists / NGOs:** Use the live map & impact stats for awareness and local advocacy.
  2. **Volunteer Mappers (HOTOSM):** Spot missing schools/clinics/*douars* on E2A and add them to OpenStreetMap—automatically improving the next Pages build.
  3. **Python / GIS Developers:** Add new provinces, Tobler's hiking-function slope routing, or GOSTnets/NetworkX road-graph routing.
  4. **ML / Satellite Researchers (Colab GPU):** Build Sentinel-2 NDSI snow-cutoff masks, Sentinel-1 SAR landslide/flood detectors, or merge Google/Microsoft Open Buildings footprints.

## 3. Verdict on E2A's Current Readiness
With a live GitHub Pages map, 29 unit tests, 30m DEM slope filtering, AI building-cluster merging, and a 44-second Colab notebook, **E2A is already a strong, launch-ready open-source starter project**. The best next step is shipping it publicly and opening clear `good first issue` tickets (new provinces, winter snow-cutoff notebook, manpower estimator) so the community can build with you.

## References
- World Bank — Morocco Post-Earthquake Reconstruction & Rural Resilience (`https://www.worldbank.org/`)
- High Commission for Planning (HCP Morocco) — Rural Territorial Disparities (`https://www.hcp.ma/`)
- WHO AccessMod 5 — Geographic Accessibility Modeling (`https://www.accessmod.org/`)
- World Bank GOSTnets (`https://github.com/worldbank/GOSTnets`) & HOTOSM (`https://www.hotosm.org/`)
- Copernicus Sentinel-2 NDSI & Sentinel-1 SAR Geohazard Monitoring (`https://www.copernicus.eu/`)
