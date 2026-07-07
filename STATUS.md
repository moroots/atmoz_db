---
last_updated: "2026-07-06"
current_focus: "atmoz_vault library scaffolded (ingest path); fetch() and array-format path still unverified"
blocked_on: null
---

## In progress
- [ ] (none — scaffolding session complete, see Next)

## Next
- [ ] Smoke-test the NetCDF/HDF5 -> Zarr ingest path — only the CSV/tabular and unclassified
      paths were verified end-to-end; the resolved zarr version (3.1.6) is newer than the
      pyproject floor (>=2.18.0) and zarr's array-creation API changed between v2 and v3
- [ ] Design a source-registry for fetch() (mirroring the opener registry) — fetch() currently
      raises NotImplementedError since CLAUDE.md doesn't pin down which external data sources
      come first
- [ ] Reconcile catalog_app/ (FastAPI upload/staging/search prototype) with CLAUDE.md §3, which
      calls a local web dashboard out of scope for MVP — currently kept running in parallel
      per explicit user decision, not resolved as a design matter

## Blocked
