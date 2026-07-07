import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .catalog.catalog import Catalog
from .compress import compress_file
from .openers import select_opener
from .openers.unclassified import UnclassifiedOpener
from .qc.validation import ValidationError, validate_array, validate_tabular
from .store.backend import LocalDiskStore

DEFAULT_VAULT_PATH = Path(os.environ.get("ATMOZ_VAULT_PATH", Path.home() / ".atmoz_vault"))


@dataclass
class IngestResult:
    path: str
    outcome: str  # 'converted' | 'skipped' | 'unclassified' | 'failed'
    detail: str = ""


def _hash_file(path: Path, chunk_size: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()


def _vault_paths(vault_path: Path) -> tuple[Path, Path]:
    vault_path.mkdir(parents=True, exist_ok=True)
    return vault_path / "catalog.sqlite", vault_path / "store"


def _dest_size(dest: Path) -> int:
    if dest.is_file():
        return dest.stat().st_size
    return sum(p.stat().st_size for p in dest.rglob("*") if p.is_file())


def ingest(path: str, vault_path: str | Path | None = None) -> list[IngestResult]:
    """Can-opener: hash/dedup, sniff, convert, validate, catalog, compress original.

    Idempotent — re-running on the same file or folder is a safe
    no-op for anything already in the vault (CLAUDE.md §4.5).
    """
    vault_path = Path(vault_path) if vault_path else DEFAULT_VAULT_PATH
    db_path, store_root = _vault_paths(vault_path)
    catalog = Catalog(db_path)
    store = LocalDiskStore(store_root)

    root = Path(path)
    files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())

    results = [_ingest_one(f, catalog, store) for f in files]
    catalog.close()
    return results


def _ingest_one(path: Path, catalog: Catalog, store: LocalDiskStore) -> IngestResult:
    content_hash = _hash_file(path)
    if catalog.has_hash(content_hash):
        return IngestResult(str(path), "skipped", "duplicate (already in vault)")

    opener = select_opener(str(path))
    kind, data, metadata = opener.open(str(path))

    if isinstance(opener, UnclassifiedOpener):
        dest = store.copy_atomic(path, store.path_for(content_hash, path.suffix))
        catalog.record(
            content_hash, str(path), kind="unclassified", status="unclassified",
            metadata=metadata, storage_path=str(dest), format=path.suffix.lstrip("."),
        )
        return IngestResult(str(path), "unclassified", "copied as-is — no opener recognized this format")

    try:
        before = path.stat().st_size
        if kind == "tabular":
            dest = store.path_for(content_hash, ".parquet")
            store.write_atomic(dest, lambda tmp: data.to_parquet(tmp))
            reloaded = pd.read_parquet(dest)
            validate_tabular(data, reloaded)
            fmt = "parquet"
        elif kind == "array":
            import zarr

            dest = store.path_for(content_hash, ".zarr")

            def _write(tmp_dir, _data=data):
                group = zarr.open_group(str(tmp_dir), mode="w")
                for name, arr in _data.items():
                    group.create_dataset(name, data=arr)

            store.write_atomic_dir(dest, _write)
            reloaded = {name: zarr.open_group(str(dest), mode="r")[name][:] for name in data}
            validate_array(data, reloaded)
            fmt = "zarr"
        else:
            raise ValidationError(f"unknown opener kind: {kind!r}")
    except ValidationError as exc:
        return IngestResult(str(path), "failed", f"validation failed — original retained, untouched: {exc}")

    catalog.record(
        content_hash, str(path), kind=kind, status="converted",
        metadata=metadata, storage_path=str(dest), format=fmt,
    )
    compress_file(path)
    after = _dest_size(dest)
    return IngestResult(str(path), "converted", f"{kind} -> {fmt}, {before} -> {after} bytes")


def fetch(source: str, variable: str, bbox=None, time_range=None, vault_path: str | Path | None = None):
    """Forward fetch-or-cache: return cached data if the catalog already
    has a matching row, otherwise fetch from `source` and cache it.

    Not yet implemented: no source adapters are registered. CLAUDE.md's
    MVP scope names the fetch contract but doesn't pin down which
    external data sources come first — wiring a real network call here
    would mean guessing at a design that hasn't actually been settled.
    """
    raise NotImplementedError(
        "fetch() has no source adapters registered yet — a source-registry design "
        "(mirroring the opener registry) needs to be settled before this can pull real data"
    )
