import os
import shutil
import tempfile
from pathlib import Path


class LocalDiskStore:
    """Local-disk storage backend.

    Callers (catalog, openers, core) never touch filesystem paths
    directly — swap this class for an object-storage backend later
    without changing any of that calling code (CLAUDE.md §4.8).
    """

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for(self, content_hash: str, suffix: str) -> Path:
        return self.root / f"{content_hash}{suffix}"

    def write_atomic(self, dest: Path, write_fn) -> Path:
        """Call write_fn(tmp_path) to produce a single file, then
        atomically rename into place — a crash mid-write must never
        leave a catalog row pointing at a partial file (CLAUDE.md §4.7).
        """
        dest.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=".tmp-")
        os.close(fd)
        tmp_path = Path(tmp_name)
        try:
            write_fn(tmp_path)
            tmp_path.replace(dest)
        finally:
            if tmp_path.exists():
                tmp_path.unlink()
        return dest

    def write_atomic_dir(self, dest: Path, write_fn) -> Path:
        """Directory-store variant of write_atomic, for formats like
        Zarr that write a directory tree rather than a single file.
        """
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp_dir = Path(tempfile.mkdtemp(dir=dest.parent, prefix=".tmp-"))
        try:
            write_fn(tmp_dir)
            tmp_dir.replace(dest)
        except Exception:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            raise
        return dest

    def copy_atomic(self, src: Path, dest: Path) -> Path:
        return self.write_atomic(dest, lambda tmp: shutil.copyfile(src, tmp))
