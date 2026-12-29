# Civic GIS & Public Accessibility Map UX — Research Notes

Primary-source design patterns from government and multilateral public-sector GIS portals (WHO AccessMod, World Bank Rural Access Index, ColorBrewer/WCAG public mapping standards) for making complex topology and accessibility data readable for non-technical citizens.

## 1. Curated Landing State (Max 1–2 Active Layers)
- **Finding:** Public accessibility portals (e.g., WHO AccessMod catchment portals) fail when they dump raw road networks (tens of thousands of segments) on top of analytical findings at initial load.
- **Application to E2A:** Default the initial view to **2 high-signal story layers**:
  1. **Underserved Douars** (clustered dynamically)
  2. **Recommended Buildable Sites** (with 5 km service catchment rings)
- Keep **Schools**, **Clinics**, **Unpaved Pistas**, and **Paved Roads** unchecked by default (one click away under *Infrastructure Context* or via preset view buttons).

## 2. Dynamic Spatial Clustering for Dense Points
- **Finding:** Rendering >1,000 individual settlement pins at provincial zoom causes severe marker saturation and hides regional patterns.
- **Application to E2A:** Enable native MapLibre GeoJSON clustering (`cluster: true`, `clusterRadius: 45`) on `underserved_douar` points so citizens see clean regional counts (`42`, `118`) that gracefully split into individual *douars* as they zoom in.

## 3. Restrained, Low-Saturation Basemap
- **Finding:** Default OpenStreetMap raster tiles contain dense commercial POIs and saturated road colors that compete visually with civic data overlays.
- **Application to E2A:** Use a muted light-canvas basemap (e.g., CartoDB Positron `light_all`) with subtle opacity so orange gap clusters, green recommended sites, and 5 km catchment circles stand out immediately.

## 4. Plain-Language Metrics & Accessible Color Hierarchy
- **Finding:** Replace GIS jargon (`osm_id`, `candidate_id`, `travel_minutes`) with citizen-facing summaries, WCAG-compliant contrast, and keyboard-accessible controls.
- **Application to E2A:** Pair each recommended site with its village name, plain-English reach (`~21,706 people`), terrain verdict (`buildable <= 15°`), and a 1-click **Fly To** button in the sidebar.

## References
- WHO AccessMod 5 — Geographic Accessibility Modeling & Catchment Visualization (`https://www.accessmod.org/`)
- ColorBrewer 2.0 — Colorblind-safe cartographic palettes (`https://colorbrewer2.org/`)
- WCAG 2.1 AA Contrast & Keyboard Accessibility Guidelines for Web Maps (`https://www.w3.org/WAI/WCAG21/quickref/`)
