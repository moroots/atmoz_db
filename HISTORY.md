---
format: history-v1
---

## 2026-07

- [x] 2026-07-06 — Renamed project atmoz_db -> atmoz-vault (GitHub repo, local dir, pyproject.toml)
- [x] 2026-07-06 — Scaffolded atmoz_vault package: openers registry, SQLite catalog, local-disk
      store, validation, compression, core ingest()/fetch(), CLI
- [x] 2026-07-06 — Verified CSV ingest end-to-end (hash-dedup, convert, validate, catalog,
      compress, idempotent re-run) and the unclassified fallback path
