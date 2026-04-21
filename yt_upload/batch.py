"""Batch upload: directory scanner, rate limiter, and orchestrator."""

import logging
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from yt_upload.config import Config
from yt_upload.metadata import parse_metadata, validate_metadata
from yt_upload.upload import upload_video

logger = logging.getLogger(__name__)


@dataclass
class UploadSuccess:
    filename: str
    video_id: str
    url: str


@dataclass
class UploadFailure:
    filename: str
    error: str


@dataclass
class BatchResult:
    successes: list[UploadSuccess] = field(default_factory=list)
    failures: list[UploadFailure] = field(default_factory=list)


def batch_upload(
    youtube_client,
    pairs: list[tuple[Path, Path]],
    config: Config,
) -> BatchResult:
    """Upload all file pairs with rate limiting, returning structured results."""
    result = BatchResult()
    rate_limiter = RateLimiter(interval=config.rate_limit_seconds)
    total = len(pairs)

    for i, (video_path, md_path) in enumerate(pairs, start=1):
        label = f"[{i}/{total}]"
        sys.stderr.write(f"{label} Uploading {video_path.name}... ")
        sys.stderr.flush()

        # Parse metadata
        try:
            metadata = parse_metadata(md_path, config)
        except Exception as e:
            error_msg = f"Metadata parse error: {e}"
            sys.stderr.write(f"FAILED ({error_msg})\n")
            result.failures.append(UploadFailure(filename=video_path.name, error=error_msg))
            continue

        # Validate metadata
        errors = validate_metadata(metadata)
        if errors:
            error_msg = f"Validation failed: {'; '.join(errors)}"
            sys.stderr.write(f"FAILED ({error_msg})\n")
            result.failures.append(UploadFailure(filename=video_path.name, error=error_msg))
            continue

        # Rate limit (wait before upload)
        rate_limiter.wait()

        # Upload
        try:
            video_id = upload_video(youtube_client, video_path, metadata)
            url = f"https://youtu.be/{video_id}"
            sys.stderr.write(f"done ({video_id})\n")
            result.successes.append(
                UploadSuccess(filename=video_path.name, video_id=video_id, url=url)
            )
        except Exception as e:
            error_msg = str(e)
            sys.stderr.write(f"FAILED ({error_msg})\n")
            result.failures.append(UploadFailure(filename=video_path.name, error=error_msg))

    # Print summary
    sys.stderr.write(
        f"\nBatch complete: {len(result.successes)} succeeded, {len(result.failures)} failed\n"
    )

    if result.successes:
        sys.stderr.write("\nSuccessful uploads:\n")
        for s in result.successes:
            sys.stderr.write(f"  {s.filename} → {s.url}\n")

    if result.failures:
        sys.stderr.write("\nFailed uploads:\n")
        for f in result.failures:
            sys.stderr.write(f"  FAILED: {f.filename} — {f.error}\n")

    sys.stderr.flush()

    # Print video URLs to stdout (machine-parseable, one per line)
    for s in result.successes:
        sys.stdout.write(f"{s.url}\n")
    sys.stdout.flush()

    return result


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
