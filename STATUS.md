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
- [ ] Fix the `atmoz-vault` console script — pyproject.toml has no [build-system] table, so the
      project is never actually built/installed and the [project.scripts] entry point silently
      doesn't exist (`uv run atmoz-vault` fails with "Permission denied"). CLI only currently
      reachable via `python -m atmoz_vault.cli`, which is not what §9 documents
- [ ] Write a test suite — there is currently none, for either atmoz_vault/ or catalog_app/
- [ ] Write real README.md content and add a LICENSE file — both required for the PyPI /
      open-source release described in CLAUDE.md §2-3, and README.md is currently empty
- [ ] Decide fate of root-level main.py — vestigial `uv init` template file ("Hello from
      atmoz-vault!"), now that atmoz_vault/ is the real package; likely dead code to remove

## Blocked
