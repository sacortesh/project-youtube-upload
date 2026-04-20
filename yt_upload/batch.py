"""Batch upload: directory scanner, rate limiter, and orchestrator."""

import logging
import time
from pathlib import Path

logger = logging.getLogger(__name__)


class RateLimiter:
    """Enforce a minimum interval between consecutive calls."""

    def __init__(self, interval: float = 60.0) -> None:
        self._interval = interval
        self._last_time: float | None = None

    def wait(self) -> None:
        """Sleep if needed so that consecutive calls are spaced by *interval*."""
        now = time.monotonic()
        if self._last_time is not None:
            elapsed = now - self._last_time
            remaining = self._interval - elapsed
            if remaining > 0:
                logger.info("Rate limit: waiting %.1f seconds", remaining)
                time.sleep(remaining)
        self._last_time = time.monotonic()


def scan_directory(dir_path: str | Path) -> list[tuple[Path, Path]]:
    """Find .mp4 files and match each to a .md metadata file.

    Matching rules (tried in order):
      1. Same stem: ``video.mp4`` ↔ ``video.md``
      2. YouTube suffix: ``video.mp4`` ↔ ``video_youtube.md``

    Returns a sorted list of (mp4_path, md_path) tuples.
    Logs warnings for unmatched .mp4 or .md files.
    """
    dir_path = Path(dir_path)

    mp4_files = {f.stem: f for f in sorted(dir_path.glob("*.mp4"))}
    md_files = {f.stem: f for f in sorted(dir_path.glob("*.md"))}

    pairs: list[tuple[Path, Path]] = []
    matched_md_stems: set[str] = set()

    for stem, mp4 in sorted(mp4_files.items()):
        md = None
        if stem in md_files:
            md = md_files[stem]
            matched_md_stems.add(stem)
        elif f"{stem}_youtube" in md_files:
            md = md_files[f"{stem}_youtube"]
            matched_md_stems.add(f"{stem}_youtube")

        if md is not None:
            pairs.append((mp4, md))
        else:
            logger.warning("No matching .md file for %s", mp4.name)

    # Warn about orphan .md files
    for stem, md in md_files.items():
        if stem not in matched_md_stems:
            logger.warning("No matching .mp4 file for %s", md.name)

    return pairs
