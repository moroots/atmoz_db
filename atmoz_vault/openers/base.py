from abc import ABC, abstractmethod


class Opener(ABC):
    """Plugin interface for format-specific ingest handlers.

    Confidence-based dispatch (rather than an extension whitelist) is
    what lets an unrecognized file fall through to the unclassified
    fallback instead of being rejected outright (CLAUDE.md §4.3). This
    is also the intended community contribution surface: a new format
    is a new file implementing this interface, registered in
    openers/__init__.py — no changes needed elsewhere.
    """

    @abstractmethod
    def sniff(self, path: str) -> float:
        """Return confidence 0.0-1.0 that this opener can handle `path`."""

    @abstractmethod
    def open(self, path: str) -> tuple[str, object, dict]:
        """Return (kind, data, metadata).

        kind: 'tabular' | 'array' | 'unclassified'
        data: pandas.DataFrame (tabular) or dict[str, numpy.ndarray] (array)
        metadata: dict of whatever can be extracted; missing fields are fine.
        """
