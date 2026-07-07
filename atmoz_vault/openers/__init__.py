from .base import Opener
from .csv_opener import CSVOpener
from .netcdf_opener import NetCDFOpener
from .hdf5_opener import HDF5Opener
from .unclassified import UnclassifiedOpener

# Minimum sniff() confidence required before a file is handed to a
# real opener instead of falling through to the unclassified fallback.
MIN_CONFIDENCE = 0.5

_REGISTRY: list[Opener] = [
    CSVOpener(),
    NetCDFOpener(),
    HDF5Opener(),
]

_FALLBACK = UnclassifiedOpener()


def select_opener(path: str) -> Opener:
    """Return the highest-confidence opener above MIN_CONFIDENCE, else the fallback."""
    best, best_score = None, 0.0
    for opener in _REGISTRY:
        score = opener.sniff(path)
        if score > best_score:
            best, best_score = opener, score
    if best is not None and best_score >= MIN_CONFIDENCE:
        return best
    return _FALLBACK


__all__ = [
    "Opener",
    "CSVOpener",
    "NetCDFOpener",
    "HDF5Opener",
    "UnclassifiedOpener",
    "select_opener",
    "MIN_CONFIDENCE",
]
