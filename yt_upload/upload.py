"""Resumable video upload to YouTube via the Data API v3."""

import logging
import sys
import time
from pathlib import Path

from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from yt_upload.metadata import VideoMetadata

logger = logging.getLogger(__name__)

MAX_RETRIES = 5
RETRYABLE_STATUS_CODES = {403, 500, 502, 503}


def _format_bytes(n: int) -> str:
    """Format byte count as a human-readable string."""
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    if n < 1024 * 1024 * 1024:
        return f"{n / (1024 * 1024):.1f} MB"
    return f"{n / (1024 * 1024 * 1024):.1f} GB"


def _print_progress(status) -> None:
    """Print upload progress to stderr using carriage return for in-place updates."""
    if status is None:
        return
    pct = int(status.progress() * 100)
    resumable_progress = status.resumable_progress
    total = status.total_size
    sys.stderr.write(
        f"\rUploading: {pct}% ({_format_bytes(resumable_progress)} / {_format_bytes(total)})"
    )
    sys.stderr.flush()


def upload_video(youtube_client, video_path: str | Path, metadata: VideoMetadata) -> str:
    """Upload a video to YouTube and return the video ID.

    Uses resumable upload via MediaFileUpload. Prints progress to stderr.
    """
    video_path = Path(video_path)

    body = {
        "snippet": {
            "title": metadata.title,
            "description": metadata.description,
            "tags": metadata.tags,
            "categoryId": metadata.category_id,
        },
        "status": {
            "privacyStatus": metadata.privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(str(video_path), resumable=True)

    request = youtube_client.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    retry = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            _print_progress(status)
            retry = 0  # reset on success
        except HttpError as e:
            if e.resp.status in RETRYABLE_STATUS_CODES and retry < MAX_RETRIES:
                retry += 1
                wait = 2 ** (retry - 1)  # 1, 2, 4, 8, 16
                logger.warning(
                    "Upload chunk failed (HTTP %s), retry %d/%d in %ds",
                    e.resp.status,
                    retry,
                    MAX_RETRIES,
                    wait,
                )
                time.sleep(wait)
            else:
                raise

    # Final 100% line
    sys.stderr.write(
        f"\rUploading: 100% ({_format_bytes(media.size())} / {_format_bytes(media.size())})\n"
    )
    sys.stderr.flush()

    video_id = response["id"]
    logger.info("Upload complete: video ID %s", video_id)
    return video_id
