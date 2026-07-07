import datetime
import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS catalog_entries (
    content_hash TEXT PRIMARY KEY,
    first_seen_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS catalog_facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_hash TEXT NOT NULL REFERENCES catalog_entries(content_hash),
    recorded_at TEXT NOT NULL,
    source_path TEXT NOT NULL,
    storage_path TEXT,
    kind TEXT NOT NULL,
    format TEXT,
    status TEXT NOT NULL,
    metadata_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_catalog_facts_hash ON catalog_facts(content_hash);
"""

_FACT_COLUMNS = (
    "content_hash", "source_path", "storage_path", "kind",
    "format", "status", "metadata_json", "recorded_at",
)


class Catalog:
    """SQLite-backed catalog: one hub row per content hash, append-only fact rows.

    Facts are never updated in place — a new catalog fact is always a
    new row (CLAUDE.md §4.6, §8). This keeps the table shapes
    compatible with the future append-only Postgres profile, where
    only the connection backend and a mutability policy flag differ.
    """

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def has_hash(self, content_hash: str) -> bool:
        cur = self._conn.execute(
            "SELECT 1 FROM catalog_entries WHERE content_hash = ?", (content_hash,)
        )
        return cur.fetchone() is not None

    def record(
        self,
        content_hash: str,
        source_path: str,
        kind: str,
        status: str,
        metadata: dict,
        storage_path: str | None = None,
        format: str | None = None,
    ) -> int:
        """Insert the hub row if new, then append a fact row. Returns the fact id."""
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self._conn:
            self._conn.execute(
                "INSERT OR IGNORE INTO catalog_entries (content_hash, first_seen_at) VALUES (?, ?)",
                (content_hash, now),
            )
            cur = self._conn.execute(
                """
                INSERT INTO catalog_facts
                    (content_hash, recorded_at, source_path, storage_path, kind, format, status, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (content_hash, now, source_path, storage_path, kind, format, status, json.dumps(metadata)),
            )
        return cur.lastrowid

    def latest_fact(self, content_hash: str) -> dict | None:
        cur = self._conn.execute(
            """
            SELECT source_path, storage_path, kind, format, status, metadata_json, recorded_at
            FROM catalog_facts WHERE content_hash = ? ORDER BY id DESC LIMIT 1
            """,
            (content_hash,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        keys = ("source_path", "storage_path", "kind", "format", "status", "metadata_json", "recorded_at")
        fact = dict(zip(keys, row))
        fact["metadata"] = json.loads(fact.pop("metadata_json"))
        return fact

    def all_facts(self) -> list[dict]:
        cur = self._conn.execute(
            """
            SELECT content_hash, source_path, storage_path, kind, format, status, metadata_json, recorded_at
            FROM catalog_facts ORDER BY id DESC
            """
        )
        keys = (
            "content_hash", "source_path", "storage_path", "kind",
            "format", "status", "metadata_json", "recorded_at",
        )
        facts = []
        for row in cur.fetchall():
            fact = dict(zip(keys, row))
            fact["metadata"] = json.loads(fact.pop("metadata_json"))
            facts.append(fact)
        return facts

    def close(self):
        self._conn.close()
