atmoz_vault — Project Guide for Claude Code

This file is the persistent context for anyone (human or Claude) working on
atmoz_vault. Read it fully before writing code. If a decision in this repo
seems to contradict something here, stop and ask rather than silently
picking one side.


1. Overview

atmoz_vault is a lightweight, zero-setup Python package that solves one
problem for atmospheric science researchers, in two directions at once:


Forward: "Have I already fetched this dataset? If yes, hand it back.
If no, fetch it, store it, catalog it — and never fetch it again."
Backward (the "can-opener"): "Here is a messy folder of files I
already have. Figure out what each one is, convert it into something
efficient, validate that nothing was lost, and never make me re-download
or reorganize this again."


Both directions are the same underlying mechanism: a catalog that answers
"do I already have this, and how do I open it" — backed by a small
relational store (metadata, provenance) and an array/tabular store
(the actual data, in an efficient native format).

2. Why This Exists (read this before optimizing anything)

This project has two audiences, deliberately, from day one:


Grad students and atmospheric science researchers. Everyone in this
field ends up with a junk drawer of redundantly-downloaded NetCDF/CSV
files with no catalog and no memory of what's already on disk.
atmoz_vault fixes that, for free, as an open-source tool.
The author's MaaS company (industrial/transit atmospheric
compliance monitoring). The relational schema and catalog design in
this package are the literal foundation the company's proprietary,
audit-grade compliance platform is built on top of later. Nothing in
this repo should make that future extension harder — see §7.


The open-source release is not a side project or a marketing exercise. It's
the first rung of the company's actual technical foundation, and it's also
a genuine contribution to a community the author is a member of (PhD,
atmospheric physics — this is "Bells Labs for Atmospheric Research" in
practice, not just branding). Treat code quality and documentation
accordingly: this ships under the author's name to people who will judge
it technically.

3. Scope

In scope for this MVP (this month)


ingest(path) — the can-opener: hash/dedup, format-sniff, convert,
validate, catalog, compress original.
fetch(source, variable, bbox, time_range) — forward fetch-or-cache.
A small opener registry with 3–4 built-in openers (CSV/TSV, NetCDF,
HDF5, unclassified fallback).
SQLite-backed catalog, local-disk Parquet/Zarr storage.
A CLI (atmoz-vault ingest <path>, atmoz-vault fetch ...,
atmoz-vault status) as a thin wrapper over the library functions —
no logic lives in the CLI layer that isn't also callable directly from
Python.
PyPI distribution (pip install atmoz-vault, imported as atmoz_vault).


Explicitly out of scope for MVP (do not build unless asked)


Docker packaging — there is no server process here to containerize;
this is a pip package. Revisit only when a shared/networked deployment
(see below) is actually being built.
A watch-folder / filesystem daemon — too much can go wrong
unsupervised; requires careful design later, not now.
A local web dashboard — real V2 feature (would let a lab group point a
shared vault at anything on their network), but is scope creep against
this MVP.
Postgres / multi-tenant / audit-versioned mode — this is the proprietary
company profile. Same schema shape, different backend and mutability
policy. Not part of the open-source MVP. See §7.
conda-forge packaging — do after PyPI is stable, not simultaneously.


4. Non-Negotiable Design Rules

These are not style preferences. Violating any of these is a design bug,
not a matter of taste — flag it rather than silently deviating.


atmoz_vault never deletes original source files. Ever. On
successful, validated ingest, the original is compressed (lossless,
reversible — e.g. zstd) as a backup artifact, never deleted. Deletion
of anything, compressed or raw, is a manual human action taken outside
this tool. There is no delete function for source files anywhere in
this codebase.
No format conversion is trusted without validation. After
converting a file to Parquet or Zarr, verify row count / shape /
checksum of decoded values against the original before doing anything
else with it (including compressing the original). If validation
fails, the original is left completely untouched and the failure is
surfaced to the user — never silently swallowed.
Unrecognized formats are never rejected. If no opener matches, copy
the raw file in as-is, catalog it as unclassified, and move on. A
file the tool doesn't understand yet is a future opener to write, not
a reason to fail.
No xarray dependency, anywhere, for any reason. Not for NetCDF
(read directly via netCDF4/h5py), not for model output, not as a
"just this one adapter" exception. If a future contributor proposes
adding it, that's a red flag to raise, not a PR to merge. See §8 for
why.
Ingest and fetch are idempotent. Running ingest() twice on the
same folder, or fetch() twice for the same source/variable/bbox/time
range, must be a safe no-op the second time (hash-based dedup for
ingest, catalog lookup for fetch).
Writes are atomic. Copy/convert to a temp path, then atomic rename
into place, then write the catalog row — in that order. A crash
mid-operation must never leave a catalog row pointing at a partial or
missing file.
Storage backend is swappable without touching calling code. Local
disk today, object storage later, via a store abstraction — never
hardcode filesystem assumptions into the catalog or opener logic.
The catalog schema must remain compatible with the future Postgres
profile. Same table shapes and semantics across SQLite (mutable,
student profile) and Postgres (append-only, audit-versioned, company
profile) — the only things that differ are connection backend and a
mutability policy flag. Don't invent SQLite-only shortcuts that would
require a schema rewrite later.


5. Architecture

Layers

#mermaid-r3mc-r4 { font-family: "Anthropic Sans", system-ui, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; font-size: 16px; fill: rgb(229, 229, 229); }
#mermaid-r3mc-r4 .edge-animation-slow { stroke-dashoffset: 900; animation: 50s linear 0s infinite normal none running dash; stroke-linecap: round; stroke-dasharray: 9, 5 !important; }
#mermaid-r3mc-r4 .edge-animation-fast { stroke-dashoffset: 900; animation: 20s linear 0s infinite normal none running dash; stroke-linecap: round; stroke-dasharray: 9, 5 !important; }
#mermaid-r3mc-r4 .error-icon { fill: rgb(204, 120, 92); }
#mermaid-r3mc-r4 .error-text { fill: rgb(51, 135, 163); stroke: rgb(51, 135, 163); }
#mermaid-r3mc-r4 .edge-thickness-normal { stroke-width: 1px; }
#mermaid-r3mc-r4 .edge-thickness-thick { stroke-width: 3.5px; }
#mermaid-r3mc-r4 .edge-pattern-solid { stroke-dasharray: 0; }
#mermaid-r3mc-r4 .edge-thickness-invisible { stroke-width: 0; fill: none; }
#mermaid-r3mc-r4 .edge-pattern-dashed { stroke-dasharray: 3; }
#mermaid-r3mc-r4 .edge-pattern-dotted { stroke-dasharray: 2; }
#mermaid-r3mc-r4 .marker { fill: rgb(161, 161, 161); stroke: rgb(161, 161, 161); }
#mermaid-r3mc-r4 .marker.cross { stroke: rgb(161, 161, 161); }
#mermaid-r3mc-r4 svg { font-family: "Anthropic Sans", system-ui, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; font-size: 16px; }
#mermaid-r3mc-r4 p { margin: 0px; }
#mermaid-r3mc-r4 .label { font-family: "Anthropic Sans", system-ui, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color: rgb(229, 229, 229); }
#mermaid-r3mc-r4 .cluster-label text { fill: rgb(51, 135, 163); }
#mermaid-r3mc-r4 .cluster-label span { color: rgb(51, 135, 163); }
#mermaid-r3mc-r4 .cluster-label span p { background-color: transparent; }
#mermaid-r3mc-r4 .label text, #mermaid-r3mc-r4 span { fill: rgb(229, 229, 229); color: rgb(229, 229, 229); }
#mermaid-r3mc-r4 .node rect, #mermaid-r3mc-r4 .node circle, #mermaid-r3mc-r4 .node ellipse, #mermaid-r3mc-r4 .node polygon, #mermaid-r3mc-r4 .node path { fill: transparent; stroke: rgb(161, 161, 161); stroke-width: 1px; }
#mermaid-r3mc-r4 .rough-node .label text, #mermaid-r3mc-r4 .node .label text, #mermaid-r3mc-r4 .image-shape .label, #mermaid-r3mc-r4 .icon-shape .label { text-anchor: middle; }
#mermaid-r3mc-r4 .node .katex path { fill: rgb(0, 0, 0); stroke: rgb(0, 0, 0); stroke-width: 1px; }
#mermaid-r3mc-r4 .rough-node .label, #mermaid-r3mc-r4 .node .label, #mermaid-r3mc-r4 .image-shape .label, #mermaid-r3mc-r4 .icon-shape .label { text-align: center; }
#mermaid-r3mc-r4 .node.clickable { cursor: pointer; }
#mermaid-r3mc-r4 .root .anchor path { stroke-width: 0; stroke: rgb(161, 161, 161); fill: rgb(161, 161, 161) !important; }
#mermaid-r3mc-r4 .arrowheadPath { fill: rgb(11, 11, 11); }
#mermaid-r3mc-r4 .edgePath .path { stroke: rgb(161, 161, 161); stroke-width: 1px; }
#mermaid-r3mc-r4 .flowchart-link { stroke: rgb(161, 161, 161); fill: none; }
#mermaid-r3mc-r4 .edgeLabel { background-color: transparent; text-align: center; }
#mermaid-r3mc-r4 .edgeLabel p { background-color: transparent; }
#mermaid-r3mc-r4 .edgeLabel rect { opacity: 0.5; background-color: transparent; fill: transparent; }
#mermaid-r3mc-r4 .labelBkg { background-color: rgba(0, 0, 0, 0.5); }
#mermaid-r3mc-r4 .cluster rect { fill: rgb(204, 120, 92); stroke: rgb(138, 115, 107); stroke-width: 1px; }
#mermaid-r3mc-r4 .cluster text { fill: rgb(51, 135, 163); }
#mermaid-r3mc-r4 .cluster span { color: rgb(51, 135, 163); }
#mermaid-r3mc-r4 div.mermaidTooltip { position: absolute; text-align: center; max-width: 200px; padding: 2px; font-family: "Anthropic Sans", system-ui, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; font-size: 12px; background: rgb(204, 120, 92); border: 1px solid rgb(138, 115, 107); border-radius: 2px; pointer-events: none; z-index: 100; }
#mermaid-r3mc-r4 .flowchartTitleText { text-anchor: middle; font-size: 18px; fill: rgb(229, 229, 229); }
#mermaid-r3mc-r4 rect.text { fill: none; stroke-width: 0; }
#mermaid-r3mc-r4 .icon-shape, #mermaid-r3mc-r4 .image-shape { background-color: transparent; text-align: center; }
#mermaid-r3mc-r4 .icon-shape p, #mermaid-r3mc-r4 .image-shape p { background-color: transparent; padding: 2px; }
#mermaid-r3mc-r4 .icon-shape .label rect, #mermaid-r3mc-r4 .image-shape .label rect { opacity: 0.5; background-color: transparent; fill: transparent; }
#mermaid-r3mc-r4 .label-icon { display: inline-block; height: 1em; overflow: visible; vertical-align: -0.125em; }
#mermaid-r3mc-r4 .node .label-icon path { fill: currentcolor; stroke: revert; stroke-width: revert; }
#mermaid-r3mc-r4 .node .neo-node { stroke: rgb(161, 161, 161); }
#mermaid-r3mc-r4 [data-look="neo"].node rect, #mermaid-r3mc-r4 [data-look="neo"].cluster rect, #mermaid-r3mc-r4 [data-look="neo"].node polygon { stroke: url("#mermaid-r3mc-r4-gradient"); filter: drop-shadow(rgb(185, 185, 185) 1px 2px 2px); }
#mermaid-r3mc-r4 [data-look="neo"].node path { stroke: url("#mermaid-r3mc-r4-gradient"); stroke-width: 1px; }
#mermaid-r3mc-r4 [data-look="neo"].node .outer-path { filter: drop-shadow(rgb(185, 185, 185) 1px 2px 2px); }
#mermaid-r3mc-r4 [data-look="neo"].node .neo-line path { stroke: rgb(161, 161, 161); filter: none; }
#mermaid-r3mc-r4 [data-look="neo"].node circle { stroke: url("#mermaid-r3mc-r4-gradient"); filter: drop-shadow(rgb(185, 185, 185) 1px 2px 2px); }
#mermaid-r3mc-r4 [data-look="neo"].node circle .state-start { fill: rgb(0, 0, 0); }
#mermaid-r3mc-r4 [data-look="neo"].icon-shape .icon { fill: url("#mermaid-r3mc-r4-gradient"); filter: drop-shadow(rgb(185, 185, 185) 1px 2px 2px); }
#mermaid-r3mc-r4 [data-look="neo"].icon-shape .icon-neo path { stroke: url("#mermaid-r3mc-r4-gradient"); filter: drop-shadow(rgb(185, 185, 185) 1px 2px 2px); }
#mermaid-r3mc-r4 :root { --mermaid-font-family: "Anthropic Sans",system-ui,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; }Ingestion / Fetch adaptersOpener registry: sniff +convertValidation: row count /checksum vs originalRelational tier: SQLitecatalog + metadataArray/tabular tier: Zarr +Parquet on local diskCatalog: one row per datasource, by hash + time +site + bbox


Relational tier — SQLite (MVP), Postgres later (company profile).
Sensor/source metadata, catalog rows, provenance. WAL mode enabled for
concurrent access.
Array/tabular tier — Zarr for volumetric/gridded data (lidar,
satellite, model grids), Parquet for tabular data (point observations,
CSV-derived data). Plain files on local disk for MVP; swappable to
object storage later without changing calling code.
Catalog — the join between the two tiers. Every ingested or fetched
dataset gets exactly one catalog row, keyed by content hash, with
whatever time/space/format metadata could be extracted.
Opener registry — plugin pattern. Each opener implements
sniff(path) -> confidence and open(path) -> (kind, data, metadata).
This is also the community contribution surface — a student with an
unusual field-campaign format writes a small opener and submits it.


Package layout

atmoz_vault/
├── core.py                  # ingest(), fetch() — the real logic
├── cli.py                   # thin argparse wrapper around core.py
├── catalog/
│   └── catalog.py           # schema, hash lookup, row read/write
├── store/
│   └── backend.py           # local disk today; swappable store interface
├── openers/
│   ├── base.py              # Opener interface: sniff() / open()
│   ├── csv_opener.py
│   ├── netcdf_opener.py      # netCDF4 / h5py directly — NOT xarray
│   ├── hdf5_opener.py
│   └── unclassified.py      # fallback: copy as-is, flag for review
├── qc/
│   └── validation.py        # row count / shape / checksum comparisons
└── compress.py               # lossless compression of validated originals

One class per file, matching the existing atmoz convention.

6. Core Flows

Ingest (can-opener)

flowchart TD
    A[Drop file or folder: ingest(path)] --> B[Hash + dedup check]
    B -->|already in vault| Z[Skip]
    B -->|new| C[Opener sniff: pick best-confidence match]
    C -->|match found| D[Convert to Parquet / Zarr]
    C -->|no match| U[Copy as-is, catalog as unclassified]
    D --> E[Validate: row count / shape / checksum vs original]
    E -->|pass| F[Write catalog row]
    E -->|fail| G[Leave original untouched, surface failure]
    F --> H[Compress original — lossless, reversible, never deleted]
    H --> I[Print summary: space before/after, what happened per file]

Fetch (forward)

flowchart TD
    A[fetch(source, variable, bbox, time_range)] --> B[Catalog lookup: does a matching row exist?]
    B -->|yes| C[Return cached data — no network call]
    B -->|no| D[Download from source]
    D --> E[Store in native format, write catalog row]
    E --> C

7. Relationship to atmoz and the Company Platform


atmoz (existing, public) provides AtmoFrame / AtmoDataset —
pandas-based, unit/coordinate-aware tabular analysis. atmoz_vault
sits underneath it as the persistence layer; atmoz classes consume
plain DataFrames/arrays that atmoz_vault hands back, and never need
to know how or where the data was stored.
Open-core boundary: the fetch/cache/catalog mechanism, the opener
registry, and the SQLite/local-disk backend are open source. The
Postgres-backed, append-only, multi-tenant, audit-versioned profile —
plus QC/calibration/compliance logic built on top — is the proprietary
layer inside the company's MaaS platform. Same schema, different
backend and mutability policy (§4.8). Do not blur this line by putting
compliance-specific logic into the open package, or by making the open
package depend on anything proprietary.
This dual purpose is deliberate: the open release builds a hiring
pipeline, a citation/credibility network, and a non-dilutive grant path
(NSF-style open-science cyberinfrastructure funding, separate from the
company's SBIR/STTR compliance-technology angle) — while simultaneously
being the literal technical foundation of the company's product.


8. Coding Style & Conventions

Author background: PhD, atmospheric physics (algorithms, instrumentation,
multi-instrument datasets). Backend engineer and CTO. Builds in public.
Works in VSCode with the interactive Python window / Jupyter notebooks.


One class per file. No exceptions without a specific reason stated
in the PR/commit.
pandas, not xarray — always. This is a deliberate, considered
choice, not an oversight to "fix." xarray's coordinate/dimension model
fits regular gridded model output; it fights the geometry of scanning
lidar (polar/spherical, non-monotonic scan patterns) and adds an
unnecessary dependency for tabular point data. Read NetCDF/HDF5 headers
and arrays directly via netCDF4/h5py. Never reach for xarray "just
for this one adapter."
Minimal dependency footprint. Every dependency is a chance for
pip install to fail on someone's laptop. Prefer stdlib
(sqlite3, hashlib) over a new package. For the MVP: zarr,
pandas, pyarrow (Parquet), a lightweight hashing/compression
library, netCDF4 and/or h5py. Justify anything beyond that.
snake_case modules, atmoz_ prefix convention across the ecosystem
(atmoz, atmoz_vault).
Immutable/append-only for anything provenance-relevant. A new
calibration or catalog fact is a new row, never an overwrite of an old
one — this is a Data Vault–inspired historization pattern
(Hub/Satellite/Link), applied even at MVP scale so the schema doesn't
need surgery when the company profile arrives.
No lock-in. Swappable storage backends, no proprietary export
format as the only format, markdown/plain formats for anything
human-facing.
Docstrings: explain why, not just what, especially for anything
touching validation, hashing, or the delete/compress boundary in §4 —
those rules are easy to accidentally violate during a refactor if the
reasoning isn't written down next to the code.


Communication style (for Claude when discussing this repo, not just coding)


Exploratory, architecture-first discussion before implementation.
Don't jump to code before the design is actually settled.
Ask genuinely open-ended clarifying questions, one at a time — not
pre-packaged multiple-choice tradeoffs when the right question is
actually open-ended.
Report honestly what worked and what didn't. A partially-working
result described accurately is worth more than a polished-looking
summary that overstates completeness.
Don't supply unstated assumptions to make a design look more finished
than it is.


9. CLI Specification

atmoz-vault ingest <path>       # can-opener: recursive if path is a directory
atmoz-vault fetch <source> --variable <v> --bbox <...> --time <range>
atmoz-vault status              # summary of catalog: counts, formats, disk usage
atmoz-vault list [--unclassified]

Flags:


--vault-path <dir> / ATMOZ_VAULT_PATH env var — override default
~/.atmoz_vault/. Required for future shared-lab-drive use cases even
though MVP is single-user.


Per-file ingest output (this is user-facing documentation of what
happened, not a debug log — treat its wording carefully):

✓ converted + validated (CSV → Parquet, 340MB → 41MB)
↷ skipped (duplicate)
⚠ unclassified — copied as-is
✗ validation failed — original retained, untouched

End-of-run summary must state, in plain language: how many files, total
space before/after, that originals were compressed (not deleted), and
that the tool will never delete anything for the user.

10. Opener Plugin Interface

pythonclass Opener:
    def sniff(self, path: str) -> float:
        """Return confidence 0.0–1.0 that this opener can handle `path`."""

    def open(self, path: str) -> tuple[str, object, dict]:
        """Return (kind, data, metadata).
        kind: 'tabular' | 'array' | 'unclassified'
        data: pandas.DataFrame (tabular) or numpy array (array)
        metadata: dict — whatever can be extracted (variables, units,
                  time range, spatial bbox); missing fields are fine.
        """

Registry selects the highest-confidence opener above a minimum threshold;
below threshold, falls through to the unclassified fallback. Adding a new
format is: write a new file implementing this interface, register it —
no changes needed elsewhere. This is the intended community contribution
path.

11. Roadmap (explicitly deferred, do not build early)


V2: local web dashboard for lab-group / shared-network use
V2: Docker packaging, once there's an actual server component to ship
V2: watch-folder ingestion (needs careful failure-mode design)
V2: conda-forge distribution
Later: Postgres/audit-versioned company profile (proprietary, separate
codebase or private extension, same catalog schema)


12. Glossary


Vault: the local storage root (default ~/.atmoz_vault/) — SQLite
catalog + Parquet/Zarr blob storage.
Can-opener: the ingest path for files a user already has, as
opposed to the forward fetch() path.
Catalog row: one entry per data source (fetched or ingested),
keyed by content hash, with whatever time/space/format metadata is
known.
Unclassified: a file no opener recognized; stored as-is, flagged
for future opener development.
