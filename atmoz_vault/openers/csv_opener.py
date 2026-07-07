import csv
from pathlib import Path

import pandas as pd

from .base import Opener


class CSVOpener(Opener):
    """Sniffs comma/tab-delimited text files and loads them with pandas."""

    _EXTENSIONS = {".csv", ".tsv", ".txt"}

    def sniff(self, path: str) -> float:
        suffix = Path(path).suffix.lower()
        if suffix not in self._EXTENSIONS:
            return 0.0
        try:
            with open(path, newline="", encoding="utf-8", errors="ignore") as f:
                sample = f.read(4096)
            csv.Sniffer().sniff(sample)
        except (csv.Error, OSError):
            return 0.0
        return 0.9 if suffix == ".csv" else 0.6

    def open(self, path: str) -> tuple[str, object, dict]:
        df = pd.read_csv(path, sep=None, engine="python")
        metadata = {
            "columns": list(df.columns),
            "n_rows": len(df),
        }
        return "tabular", df, metadata
