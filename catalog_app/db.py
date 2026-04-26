import sqlite3
from pathlib import Path

DB_PATH = Path("catalog.db")

def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_conn() as conn:
        # Create table with metadata columns (new installs)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS datasets (
            id INTEGER PRIMARY KEY,
            original_name TEXT,
            staging_path TEXT,
            size_bytes INTEGER,
            status TEXT,
            category TEXT,
            title TEXT,
            description TEXT,
            tags TEXT
        )
        """)

        # Enforce uniqueness of original file names to avoid duplicate rows
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_datasets_original_name ON datasets(original_name)")

        # For existing databases, ensure the new columns exist (safe ALTER TABLE)
        cur = conn.execute("PRAGMA table_info(datasets)")
        existing = [r[1] for r in cur.fetchall()]
        for col in ("category", "title", "description", "tags"):
            if col not in existing:
                conn.execute(f"ALTER TABLE datasets ADD COLUMN {col} TEXT")
