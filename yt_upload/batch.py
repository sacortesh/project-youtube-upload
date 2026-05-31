"""Batch upload: directory scanner, rate limiter, and orchestrator."""

import logging
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from yt_upload.config import Config
from yt_upload.metadata import is_uploaded, mark_uploaded, parse_metadata, validate_metadata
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
    playlist_id: str = ""


def batch_upload(
    youtube_client,
    pairs: list[tuple[Path, Path]],
    config: Config,
    limit: int = 0,
) -> BatchResult:
    """Upload all file pairs with rate limiting, returning structured results."""
    from yt_upload.playlist import add_video_to_playlist, find_or_create_playlist

    result = BatchResult()
    rate_limiter = RateLimiter(interval=config.rate_limit_seconds)
    total = len(pairs)
    source: str = ""
    uploaded_count = 0

    for i, (video_path, md_path) in enumerate(pairs, start=1):
        if limit and uploaded_count >= limit:
            logger.info("Limit of %d reached, stopping.", limit)
            break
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

        # Track source (warn if inconsistent across the batch)
        if metadata.source:
            if not source:
                source = metadata.source
            elif source != metadata.source:
                logger.warning(
                    "source mismatch: expected %r, got %r in %s",
                    source, metadata.source, video_path.name,
                )

        # Rate limit (wait before upload)
        rate_limiter.wait()

        # Upload
        try:
            video_id = upload_video(youtube_client, video_path, metadata)
            url = f"https://youtu.be/{video_id}"
            sys.stderr.write(f"done ({video_id})\n")
            mark_uploaded(md_path, video_id)
            uploaded_count += 1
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

    # Playlist: find or create, then add all successful uploads in order
    if source and result.successes:
        sys.stderr.write(f"\nPlaylist source: {source}\n")
        try:
            playlist_id = find_or_create_playlist(youtube_client, source)
            for s in result.successes:
                add_video_to_playlist(youtube_client, playlist_id, s.video_id)
                sys.stderr.write(f"  Added to playlist: {s.filename}\n")
            sys.stderr.write(f"Playlist: https://www.youtube.com/playlist?list={playlist_id}\n")
            result.playlist_id = playlist_id
        except Exception as e:
            logger.error("Playlist creation/population failed: %s", e)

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
            if is_uploaded(md):
                logger.info("Skipping already uploaded: %s", mp4.name)
            else:
                pairs.append((mp4, md))
        else:
            logger.warning("No matching .md file for %s", mp4.name)

    # Warn about orphan .md files
    for stem, md in md_files.items():
        if stem not in matched_md_stems:
            logger.warning("No matching .mp4 file for %s", md.name)

    return pairs
