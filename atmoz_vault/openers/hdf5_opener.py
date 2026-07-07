from pathlib import Path

import h5py
import numpy as np

from .base import Opener


class HDF5Opener(Opener):
    """Reads HDF5 files directly via h5py — no xarray (CLAUDE.md §8)."""

    _EXTENSIONS = {".h5", ".hdf5", ".he5"}

    def sniff(self, path: str) -> float:
        if Path(path).suffix.lower() not in self._EXTENSIONS:
            return 0.0
        return 0.9 if h5py.is_hdf5(path) else 0.0

    def open(self, path: str) -> tuple[str, object, dict]:
        data = {}
        metadata = {"datasets": {}, "global_attrs": {}}

        def visit(name, obj):
            if isinstance(obj, h5py.Dataset):
                data[name] = np.asarray(obj[()])
                metadata["datasets"][name] = {
                    "shape": obj.shape,
                    "dtype": str(obj.dtype),
                }

        with h5py.File(path, "r") as f:
            f.visititems(visit)
            for attr in f.attrs:
                metadata["global_attrs"][attr] = f.attrs[attr]
        return "array", data, metadata
