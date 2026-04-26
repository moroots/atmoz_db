from fastapi import FastAPI, UploadFile, File, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import shutil
import json
import sqlite3

import db

app = FastAPI()
db.init_db()

STAGING_DIR = Path(__file__).resolve().parent / "data" / "staging"
STAGING_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
def index():
    return Path("static/index.html").read_text()

@app.post("/upload")
async def upload(request: Request):
    """Accept files and an optional `metadata` form field (JSON mapping filename->meta).
    Example metadata JSON: {"file1.txt": {"title":"..","description":"..","tags":"a,b"}, ...}
    """
    form = await request.form()
    # files may be present as a list under 'files'
    files = form.getlist("files")

    # Accept global metadata fields to apply to all files in this upload
    category = form.get("category")
    description = form.get("description")
    tags = form.get("tags")

    rows = []
    skipped = []
    with db.get_conn() as conn:
        # organize staging by category when provided
        safe_category = None
        if category:
            safe_category = Path(category).name
        for f in files:
            # if a dataset with same original_name exists, skip to avoid duplicates
            cur_check = conn.execute("SELECT id FROM datasets WHERE original_name = ?", (f.filename,))
            existing = cur_check.fetchone()
            if existing:
                skipped.append(existing[0])
                continue
            safe_name = Path(f.filename).name
            if safe_category:
                category_dir = STAGING_DIR / safe_category
                category_dir.mkdir(parents=True, exist_ok=True)
                dest = category_dir / safe_name
            else:
                dest = STAGING_DIR / safe_name

            # Stream-copy file to disk to avoid loading whole file into memory
            with dest.open("wb") as buffer:
                try:
                    # f.file is a SpooledTemporaryFile / file-like object
                    f.file.seek(0)
                except Exception:
                    pass
                shutil.copyfileobj(f.file, buffer)
            # ensure UploadFile resources are cleaned up
            try:
                await f.close()
            except Exception:
                try:
                    f.file.close()
                except Exception:
                    pass

            size = dest.stat().st_size

            # Use provided global metadata (category, description, tags)
            try:
                cur = conn.execute(
                    """
                    INSERT INTO datasets
                    (original_name, staging_path, size_bytes, status, category, description, tags)
                    VALUES (?, ?, ?, 'staged', ?, ?, ?)
                    """,
                    (f.filename, str(dest), size, safe_category, description, tags)
                )
                rows.append(cur.lastrowid)
            except sqlite3.IntegrityError:
                # another process may have inserted same filename concurrently
                cur2 = conn.execute("SELECT id FROM datasets WHERE original_name = ?", (f.filename,))
                found = cur2.fetchone()
                if found:
                    skipped.append(found[0])
                else:
                    raise

    return {"inserted_ids": rows, "skipped_ids": skipped}

@app.get("/datasets")
def list_datasets(q: str = None):
    with db.get_conn() as conn:
        if q:
            like = f"%{q}%"
            cur = conn.execute(
                "SELECT id, original_name, category, title, description, tags, size_bytes, status FROM datasets "
                "WHERE original_name LIKE ? OR title LIKE ? OR description LIKE ? OR tags LIKE ? OR category LIKE ? "
                "ORDER BY id DESC",
                (like, like, like, like, like)
            )
        else:
            cur = conn.execute(
                "SELECT id, original_name, category, title, description, tags, size_bytes, status FROM datasets ORDER BY id DESC"
            )

        rows = []
        for r in cur.fetchall():
            rows.append({
                "id": r[0],
                "name": r[1],
                "category": r[2],
                "title": r[3],
                "description": r[4],
                "tags": r[5],
                "size": r[6],
                "status": r[7]
            })
    return rows


@app.get("/search")
def search_datasets(category: str = None, description: str = None, tags: str = None):
    """Search datasets by category, description, and tags.
    - `category`: substring match against the category column
    - `description`: substring match against description
    - `tags`: comma-separated tags; matches any tag via LIKE
    """
    with db.get_conn() as conn:
        conditions = []
        params = []
        if category:
            conditions.append("category LIKE ?")
            params.append(f"%{category}%")
        if description:
            conditions.append("description LIKE ?")
            params.append(f"%{description}%")
        if tags:
            tag_list = [t.strip() for t in tags.split(',') if t.strip()]
            tag_conds = []
            for t in tag_list:
                tag_conds.append("tags LIKE ?")
                params.append(f"%{t}%")
            if tag_conds:
                conditions.append("(" + " OR ".join(tag_conds) + ")")

        sql = "SELECT id, original_name, category, description, tags, size_bytes, status, staging_path FROM datasets"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)

        cur = conn.execute(sql + " ORDER BY id DESC", tuple(params))
        rows = []
        for r in cur.fetchall():
            rows.append({
                "id": r[0],
                "name": r[1],
                "category": r[2],
                "description": r[3],
                "tags": r[4],
                "size": r[5],
                "status": r[6],
                "path": r[7]
            })
    return rows

@app.post('/datasets/metadata')
def bulk_update_metadata(payload: dict):
    """Payload options:
    - {"ids": [1,2,3], "metadata": {"title":"","description":"","tags":"a,b"}}
    - {"q": "search term", "metadata": {...}} -- applies to matching rows
    """
    ids = payload.get('ids')
    q = payload.get('q')
    metadata = payload.get('metadata') or {}

    if not metadata:
        return {"updated_ids": []}

    with db.get_conn() as conn:
        target_ids = []
        if ids and isinstance(ids, list):
            target_ids = ids
        elif q:
            like = f"%{q}%"
            cur = conn.execute(
                "SELECT id FROM datasets WHERE original_name LIKE ? OR title LIKE ? OR description LIKE ? OR tags LIKE ?",
                (like, like, like, like)
            )
            target_ids = [r[0] for r in cur.fetchall()]

        for tid in target_ids:
            fields = []
            values = []
            for col in ('title', 'description', 'tags'):
                if col in metadata:
                    fields.append(f"{col} = ?")
                    values.append(metadata.get(col))
            if not fields:
                continue
            values.append(tid)
            conn.execute(f"UPDATE datasets SET {', '.join(fields)} WHERE id = ?", values)

    return {"updated_ids": target_ids}
