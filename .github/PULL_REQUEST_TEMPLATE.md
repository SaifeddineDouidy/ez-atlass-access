## Summary
<!-- What does this PR change and why? Link the issue if applicable (Closes #123). -->

## Methodology & Verification Checklist
- [ ] **Tests (TDD):** Added or updated unit tests at public seams (`uv run pytest` passes).
- [ ] **Linting:** `uv run ruff check .` passes with zero warnings.
- [ ] **Documentation:** Updated `docs/adr/` if modeling formulas, thresholds, or architecture changed.
- [ ] **Data Hygiene:** No raw/generated `.geojson`, `.tif`, or `.parquet` files committed (`web/data/` stays gitignored).
- [ ] **Zero Paid Infra:** Core CLI stays free and CPU-friendly (heavy ML/satellite workloads live in `notebooks/`).

## How to Verify
```bash
uv run pytest
uv run ruff check .
```
