from pathlib import Path

import netCDF4
import numpy as np

from .base import Opener


class NetCDFOpener(Opener):
    """Reads NetCDF files directly via netCDF4 — no xarray (CLAUDE.md §8)."""

    _EXTENSIONS = {".nc", ".nc4", ".netcdf", ".cdf"}

    def sniff(self, path: str) -> float:
        if Path(path).suffix.lower() not in self._EXTENSIONS:
            return 0.0
        try:
            with netCDF4.Dataset(path, "r"):
                pass
        except OSError:
            return 0.0
        return 0.95

    def open(self, path: str) -> tuple[str, object, dict]:
        data = {}
        metadata = {"variables": {}, "global_attrs": {}}
        with netCDF4.Dataset(path, "r") as ds:
            for name, var in ds.variables.items():
                data[name] = np.asarray(var[:])
                metadata["variables"][name] = {
                    "dimensions": var.dimensions,
                    "shape": var.shape,
                    "units": getattr(var, "units", None),
                }
            for attr in ds.ncattrs():
                metadata["global_attrs"][attr] = getattr(ds, attr)
        return "array", data, metadata
