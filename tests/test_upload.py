"""Unit tests for yt_upload.upload."""

from unittest.mock import MagicMock, patch

import pytest

from yt_upload.metadata import VideoMetadata
from yt_upload.upload import upload_video


@pytest.fixture
def metadata():
    return VideoMetadata(
        title="Test Video",
        description="A test description",
        tags=["tag1", "tag2"],
        category_id="22",
        privacy_status="private",
    )


@pytest.fixture
def mock_youtube():
    """Return a mock YouTube client whose videos().insert().next_chunk() works."""
    client = MagicMock()
    request = MagicMock()
    # next_chunk returns (status, response) — None status on final chunk
    request.next_chunk.return_value = (None, {"id": "abc123"})
    client.videos.return_value.insert.return_value = request
    return client


def test_upload_returns_video_id(mock_youtube, metadata, tmp_path):
    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    with patch("yt_upload.upload.MediaFileUpload"):
        video_id = upload_video(mock_youtube, video_file, metadata)

    assert video_id == "abc123"


def test_upload_sends_correct_snippet(mock_youtube, metadata, tmp_path):
    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    with patch("yt_upload.upload.MediaFileUpload"):
        upload_video(mock_youtube, video_file, metadata)

    call_kwargs = mock_youtube.videos().insert.call_args
    body = call_kwargs.kwargs.get("body") or call_kwargs[1]["body"]
    assert body["snippet"]["title"] == "Test Video"
    assert body["snippet"]["description"] == "A test description"
    assert body["snippet"]["tags"] == ["tag1", "tag2"]
    assert body["snippet"]["categoryId"] == "22"


def test_upload_sends_correct_status(mock_youtube, metadata, tmp_path):
    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    with patch("yt_upload.upload.MediaFileUpload"):
        upload_video(mock_youtube, video_file, metadata)

    call_kwargs = mock_youtube.videos().insert.call_args
    body = call_kwargs.kwargs.get("body") or call_kwargs[1]["body"]
    assert body["status"]["privacyStatus"] == "private"


def test_upload_sends_part_snippet_and_status(mock_youtube, metadata, tmp_path):
    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    with patch("yt_upload.upload.MediaFileUpload"):
        upload_video(mock_youtube, video_file, metadata)

    call_kwargs = mock_youtube.videos().insert.call_args
    part = call_kwargs.kwargs.get("part") or call_kwargs[1]["part"]
    assert "snippet" in part
    assert "status" in part


def test_upload_handles_multi_chunk(tmp_path):
    """Upload loops through multiple chunks before getting a response."""
    client = MagicMock()
    request = MagicMock()
    # Two progress chunks, then final response
    request.next_chunk.side_effect = [
        (MagicMock(progress=lambda: 0.5), None),
        (MagicMock(progress=lambda: 0.9), None),
        (None, {"id": "xyz789"}),
    ]
    client.videos.return_value.insert.return_value = request

    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    meta = VideoMetadata(title="Multi Chunk")

    with patch("yt_upload.upload.MediaFileUpload"):
        video_id = upload_video(client, video_file, meta)

    assert video_id == "xyz789"
    assert request.next_chunk.call_count == 3
