from .base import Opener


class UnclassifiedOpener(Opener):
    """Fallback for any format no other opener recognizes.

    Always matches at a low, fixed confidence so the registry only
    picks it when nothing else claims the file (CLAUDE.md §4.3) — an
    unrecognized file is copied in as-is and flagged for a future
    opener, never rejected.
    """

    CONFIDENCE = 0.01

    def sniff(self, path: str) -> float:
        return self.CONFIDENCE

    def open(self, path: str) -> tuple[str, object, dict]:
        return "unclassified", path, {}
