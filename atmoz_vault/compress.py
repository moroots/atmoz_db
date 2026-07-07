from pathlib import Path

import zstandard as zstd


def compress_file(path: str | Path, level: int = 9) -> Path:
    """Losslessly compress `path` to `<path>.zst` alongside the original.

    Never deletes or modifies `path` itself — deletion of anything,
    compressed or raw, is a manual human action taken outside this
    tool (CLAUDE.md §4.1).
    """
    src = Path(path)
    dest = src.with_suffix(src.suffix + ".zst")
    cctx = zstd.ZstdCompressor(level=level)
    with open(src, "rb") as f_in, open(dest, "wb") as f_out:
        cctx.copy_stream(f_in, f_out)
    return dest
