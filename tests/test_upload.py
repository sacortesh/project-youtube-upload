"""Unit tests for yt_upload.upload."""

from unittest.mock import MagicMock, patch

import pytest
from googleapiclient.errors import HttpError

from yt_upload.metadata import VideoMetadata
from yt_upload.upload import _format_bytes, _print_progress, upload_video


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


def _mock_media(size=100):
    """Create a mock MediaFileUpload with a working size() method."""
    m = MagicMock()
    m.size.return_value = size
    return m


def test_upload_returns_video_id(mock_youtube, metadata, tmp_path):
    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media()):
        video_id = upload_video(mock_youtube, video_file, metadata)

    assert video_id == "abc123"


def test_upload_sends_correct_snippet(mock_youtube, metadata, tmp_path):
    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media()):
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

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media()):
        upload_video(mock_youtube, video_file, metadata)

    call_kwargs = mock_youtube.videos().insert.call_args
    body = call_kwargs.kwargs.get("body") or call_kwargs[1]["body"]
    assert body["status"]["privacyStatus"] == "private"


def test_upload_sends_part_snippet_and_status(mock_youtube, metadata, tmp_path):
    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media()):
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
    status1 = MagicMock()
    status1.progress.return_value = 0.5
    status1.resumable_progress = 5_000_000
    status1.total_size = 10_000_000

    status2 = MagicMock()
    status2.progress.return_value = 0.9
    status2.resumable_progress = 9_000_000
    status2.total_size = 10_000_000

    request.next_chunk.side_effect = [
        (status1, None),
        (status2, None),
        (None, {"id": "xyz789"}),
    ]
    client.videos.return_value.insert.return_value = request

    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    meta = VideoMetadata(title="Multi Chunk")

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media(10_000_000)):
        video_id = upload_video(client, video_file, meta)

    assert video_id == "xyz789"
    assert request.next_chunk.call_count == 3


# --- Progress callback tests ---


def test_format_bytes_mb():
    assert _format_bytes(12_300_000) == "11.7 MB"


def test_format_bytes_kb():
    assert _format_bytes(2048) == "2.0 KB"


def test_format_bytes_small():
    assert _format_bytes(500) == "500 B"


def test_format_bytes_gb():
    assert _format_bytes(2 * 1024 * 1024 * 1024) == "2.0 GB"


def test_print_progress_writes_to_stderr(capsys):
    status = MagicMock()
    status.progress.return_value = 0.45
    status.resumable_progress = 12_300_000
    status.total_size = 27_400_000

    _print_progress(status)

    captured = capsys.readouterr()
    assert "45%" in captured.err
    assert "11.7 MB" in captured.err
    assert "26.1 MB" in captured.err


def test_print_progress_none_does_nothing(capsys):
    _print_progress(None)
    captured = capsys.readouterr()
    assert captured.err == ""


def test_upload_prints_progress_to_stderr(tmp_path, capsys):
    """Multi-chunk upload prints progress lines with carriage returns."""
    client = MagicMock()
    request = MagicMock()

    status1 = MagicMock()
    status1.progress.return_value = 0.5
    status1.resumable_progress = 5_000_000
    status1.total_size = 10_000_000

    request.next_chunk.side_effect = [
        (status1, None),
        (None, {"id": "prog123"}),
    ]
    client.videos.return_value.insert.return_value = request

    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    mock_media = MagicMock()
    mock_media.size.return_value = 10_000_000

    meta = VideoMetadata(title="Progress Test")

    with patch("yt_upload.upload.MediaFileUpload", return_value=mock_media):
        video_id = upload_video(client, video_file, meta)

    assert video_id == "prog123"
    captured = capsys.readouterr()
    assert "50%" in captured.err
    assert "100%" in captured.err
    assert "\r" in captured.err


# --- Retry tests ---


def _make_http_error(status_code):
    """Create an HttpError with the given status code."""
    resp = MagicMock()
    resp.status = status_code
    return HttpError(resp, b"error")


def test_retry_on_5xx_then_succeed(tmp_path):
    """Retries on 503 and succeeds on next attempt."""
    client = MagicMock()
    request = MagicMock()
    request.next_chunk.side_effect = [
        _make_http_error(503),
        (None, {"id": "retry_ok"}),
    ]
    client.videos.return_value.insert.return_value = request

    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    meta = VideoMetadata(title="Retry Test")

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media()):
        with patch("yt_upload.upload.time.sleep") as mock_sleep:
            video_id = upload_video(client, video_file, meta)

    assert video_id == "retry_ok"
    mock_sleep.assert_called_once_with(1)  # 2^0 = 1s


def test_retry_on_403_then_succeed(tmp_path):
    """Retries on 403 rate limit and succeeds."""
    client = MagicMock()
    request = MagicMock()
    request.next_chunk.side_effect = [
        _make_http_error(403),
        (None, {"id": "rate_ok"}),
    ]
    client.videos.return_value.insert.return_value = request

    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    meta = VideoMetadata(title="Rate Limit Test")

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media()):
        with patch("yt_upload.upload.time.sleep"):
            video_id = upload_video(client, video_file, meta)

    assert video_id == "rate_ok"


def test_fail_immediately_on_400(tmp_path):
    """Permanent 400 error raises immediately without retry."""
    client = MagicMock()
    request = MagicMock()
    request.next_chunk.side_effect = _make_http_error(400)
    client.videos.return_value.insert.return_value = request

    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    meta = VideoMetadata(title="Perm Error Test")

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media()):
        with patch("yt_upload.upload.time.sleep") as mock_sleep:
            with pytest.raises(HttpError):
                upload_video(client, video_file, meta)

    mock_sleep.assert_not_called()
    assert request.next_chunk.call_count == 1


def test_fail_after_max_retries(tmp_path):
    """Gives up after MAX_RETRIES attempts on retryable errors."""
    client = MagicMock()
    request = MagicMock()
    # 6 errors: 5 retries + 1 final failure
    request.next_chunk.side_effect = [_make_http_error(503)] * 6
    client.videos.return_value.insert.return_value = request

    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    meta = VideoMetadata(title="Max Retry Test")

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media()):
        with patch("yt_upload.upload.time.sleep"):
            with pytest.raises(HttpError):
                upload_video(client, video_file, meta)

    assert request.next_chunk.call_count == 6  # 1 initial + 5 retries


def test_exponential_backoff_timing(tmp_path):
    """Backoff waits increase exponentially: 1, 2, 4s."""
    client = MagicMock()
    request = MagicMock()
    request.next_chunk.side_effect = [
        _make_http_error(500),
        _make_http_error(500),
        _make_http_error(500),
        (None, {"id": "backoff_ok"}),
    ]
    client.videos.return_value.insert.return_value = request

    video_file = tmp_path / "video.mp4"
    video_file.write_bytes(b"\x00" * 100)

    meta = VideoMetadata(title="Backoff Test")

    with patch("yt_upload.upload.MediaFileUpload", return_value=_mock_media()):
        with patch("yt_upload.upload.time.sleep") as mock_sleep:
            upload_video(client, video_file, meta)

    assert mock_sleep.call_args_list == [
        ((1,),),
        ((2,),),
        ((4,),),
    ]
