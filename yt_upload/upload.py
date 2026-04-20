"""Resumable video upload to YouTube via the Data API v3."""

import logging
from pathlib import Path

from googleapiclient.http import MediaFileUpload

from yt_upload.metadata import VideoMetadata

logger = logging.getLogger(__name__)


def upload_video(youtube_client, video_path: str | Path, metadata: VideoMetadata) -> str:
    """Upload a video to YouTube and return the video ID.

    Uses resumable upload via MediaFileUpload.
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
        _, response = request.next_chunk()

    video_id = response["id"]
    logger.info("Upload complete: video ID %s", video_id)
    return video_id
