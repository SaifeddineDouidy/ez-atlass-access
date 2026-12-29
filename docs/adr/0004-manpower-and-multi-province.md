# ADR 0004 — Rural Manpower Estimator & Multi-Province Expansion

- **Status:** Accepted
- **Date:** 2026-12-29
- **Context:** Citizens, NGOs, and local planners asked two practical questions: (1) *"How many teachers or nurses would each recommended site actually need?"* and (2) *"Can we run E2A on neighboring High Atlas provinces like Taroudant and Azilal?"* Empirical testing on live Al Haouz OSM data also revealed that commune-level census counts (~20,000 people) are sometimes tagged onto a single `place=village` node, distorting site ranking and staffing estimates.

## Decisions
1. **Single-Node Rural Population Cap (`MAX_SINGLE_DOUAR_POPULATION = 3000`):** Prevents commune-level OSM census tags (e.g., *Tidili Mesfioua* = 21,706 on one node) from overwhelming multi-village clusters during greedy placement and staffing estimation.
2. **Transparent Manpower Baselines (`src/ez_atlass_access/manpower.py`):**
   - **Primary Schools:** `12%` of covered population estimated as primary-school age (6–11, HCP Morocco rural demographic pyramid) → `1 teacher per 28 students` (min `1` multi-grade teacher), `1 classroom per teacher`.
   - **Rural Clinics (*Formations Sanitaires de Base*):** `1 nurse per 2,500 residents` (min `1`), `1 doctor per 7,500 residents` (`0` for small hamlets, `1+` for larger rural hubs).
3. **Multi-Province Registry (`osm.py`, `cli.py`):** Added `TAROUDANT` and `AZILAL` alongside `AL_HAOUZ` so contributors can run `ez-atlass-access fetch --region taroudant` or `azilal` out of the box and open PRs for any Moroccan province.
