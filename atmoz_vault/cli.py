import argparse
from pathlib import Path

from . import core
from .catalog.catalog import Catalog

_SYMBOLS = {
    "converted": "✓",
    "skipped": "↷",
    "unclassified": "⚠",
    "failed": "✗",
}


def _cmd_ingest(args):
    results = core.ingest(args.path, vault_path=args.vault_path)
    for r in results:
        symbol = _SYMBOLS.get(r.outcome, "?")
        print(f"{symbol} {r.path} — {r.detail}")

    n_converted = sum(1 for r in results if r.outcome == "converted")
    n_skipped = sum(1 for r in results if r.outcome == "skipped")
    n_unclassified = sum(1 for r in results if r.outcome == "unclassified")
    n_failed = sum(1 for r in results if r.outcome == "failed")
    print(
        f"\n{len(results)} files processed: {n_converted} converted, "
        f"{n_skipped} skipped (duplicates), {n_unclassified} unclassified, {n_failed} failed."
    )
    print(
        "Originals were compressed alongside the vault, never deleted — "
        "atmoz_vault will never delete anything for you."
    )


def _cmd_fetch(args):
    core.fetch(
        args.source, variable=args.variable, bbox=args.bbox, time_range=args.time,
        vault_path=args.vault_path,
    )


def _cmd_status(args):
    vault_path = Path(args.vault_path) if args.vault_path else core.DEFAULT_VAULT_PATH
    db_path, _ = core._vault_paths(vault_path)
    if not db_path.exists():
        print(f"No vault found at {vault_path}")
        return
    catalog = Catalog(db_path)
    facts = catalog.all_facts()
    catalog.close()

    by_status = {}
    for f in facts:
        by_status[f["status"]] = by_status.get(f["status"], 0) + 1
    print(f"Vault: {vault_path}")
    print(f"Total catalog entries: {len(facts)}")
    for status, count in sorted(by_status.items()):
        print(f"  {status}: {count}")


def _cmd_list(args):
    vault_path = Path(args.vault_path) if args.vault_path else core.DEFAULT_VAULT_PATH
    db_path, _ = core._vault_paths(vault_path)
    catalog = Catalog(db_path)
    facts = catalog.all_facts()
    catalog.close()

    if args.unclassified:
        facts = [f for f in facts if f["status"] == "unclassified"]
    for f in facts:
        print(f"{f['content_hash'][:12]}  {f['status']:12}  {f['source_path']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="atmoz-vault")
    parser.add_argument(
        "--vault-path", default=None, help="Override ATMOZ_VAULT_PATH / ~/.atmoz_vault/"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Can-opener: ingest a file or folder")
    p_ingest.add_argument("path")
    p_ingest.set_defaults(func=_cmd_ingest)

    p_fetch = sub.add_parser("fetch", help="Forward fetch-or-cache")
    p_fetch.add_argument("source")
    p_fetch.add_argument("--variable", required=True)
    p_fetch.add_argument("--bbox")
    p_fetch.add_argument("--time")
    p_fetch.set_defaults(func=_cmd_fetch)

    p_status = sub.add_parser("status", help="Summary of catalog: counts, formats, disk usage")
    p_status.set_defaults(func=_cmd_status)

    p_list = sub.add_parser("list", help="List catalog entries")
    p_list.add_argument("--unclassified", action="store_true")
    p_list.set_defaults(func=_cmd_list)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
