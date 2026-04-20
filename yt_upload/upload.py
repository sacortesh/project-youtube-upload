"""Resumable video upload to YouTube via the Data API v3."""

import logging
import sys
from pathlib import Path

from googleapiclient.http import MediaFileUpload

from yt_upload.metadata import VideoMetadata

logger = logging.getLogger(__name__)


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
        },
    }

    media = MediaFileUpload(str(video_path), resumable=True)

    request = youtube_client.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        _print_progress(status)

    # Final 100% line
    sys.stderr.write(
        f"\rUploading: 100% ({_format_bytes(media.size())} / {_format_bytes(media.size())})\n"
    )
    sys.stderr.flush()

    video_id = response["id"]
    logger.info("Upload complete: video ID %s", video_id)
    return video_id
