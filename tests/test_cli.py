"""Tests for the CLI entry point."""

import logging
import os
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from yt_upload.cli import _setup_logging, main


@patch("yt_upload.auth.build_youtube_client")
@patch("yt_upload.cli.load_config")
def test_check_prints_channel_name_on_success(mock_load_config, mock_build):
    mock_load_config.return_value = MagicMock()
    mock_youtube = MagicMock()
    mock_youtube.channels().list().execute.return_value = {
        "items": [{"snippet": {"title": "My Channel"}}]
    }
    mock_build.return_value = mock_youtube

    runner = CliRunner()
    result = runner.invoke(main, ["--check"])

    assert result.exit_code == 0
    assert "My Channel" in result.output
    assert "Credentials OK" in result.output


@patch("yt_upload.auth.build_youtube_client")
@patch("yt_upload.cli.load_config")
def test_check_fails_when_no_channel_found(mock_load_config, mock_build):
    mock_load_config.return_value = MagicMock()
    mock_youtube = MagicMock()
    mock_youtube.channels().list().execute.return_value = {"items": []}
    mock_build.return_value = mock_youtube

    runner = CliRunner()
    result = runner.invoke(main, ["--check"])

    assert result.exit_code != 0


@patch("yt_upload.auth.build_youtube_client")
@patch("yt_upload.cli.load_config")
def test_check_fails_on_api_error(mock_load_config, mock_build):
    mock_load_config.return_value = MagicMock()
    mock_build.side_effect = Exception("Invalid credentials")

    runner = CliRunner()
    result = runner.invoke(main, ["--check"])

    assert result.exit_code != 0
    assert "Invalid credentials" in result.output


def test_help_shows_all_options():
    runner = CliRunner()
    result = runner.invoke(main, ["--help"])

    assert result.exit_code == 0
    for opt in ["--dir", "--check", "--privacy", "--config", "--dry-run", "--verbose"]:
        assert opt in result.output


@patch("yt_upload.cli.load_config")
def test_no_args_shows_error(mock_load_config):
    mock_load_config.return_value = MagicMock()
    runner = CliRunner()
    result = runner.invoke(main, [])

    assert result.exit_code != 0


@patch("yt_upload.cli.load_config")
def test_single_upload_missing_video_file(mock_load_config, tmp_path):
    mock_load_config.return_value = MagicMock()
    md_file = tmp_path / "test.md"
    md_file.write_text("---\ntitle: Test\n---\n")

    runner = CliRunner()
    result = runner.invoke(main, ["nonexistent.mp4", str(md_file)])

    assert result.exit_code != 0
    assert "not found" in result.output


@patch("yt_upload.upload.upload_video", return_value="abc123")
@patch("yt_upload.auth.build_youtube_client")
@patch("yt_upload.cli.load_config")
def test_single_upload_success(mock_load_config, mock_build, mock_upload, tmp_path):
    from yt_upload.config import Config

    mock_load_config.return_value = Config()
    mock_build.return_value = MagicMock()

    video = tmp_path / "test.mp4"
    video.write_bytes(b"\x00" * 100)
    md = tmp_path / "test.md"
    md.write_text("---\ntitle: My Video\n---\n")

    runner = CliRunner()
    result = runner.invoke(main, [str(video), str(md)])

    assert result.exit_code == 0
    assert "https://youtu.be/abc123" in result.output
    mock_upload.assert_called_once()


@patch("yt_upload.cli.load_config")
def test_single_upload_dry_run(mock_load_config, tmp_path):
    from yt_upload.config import Config

    mock_load_config.return_value = Config()

    video = tmp_path / "test.mp4"
    video.write_bytes(b"\x00" * 100)
    md = tmp_path / "test.md"
    md.write_text("---\ntitle: Dry Run Video\ntags: [a, b]\n---\n")

    runner = CliRunner()
    result = runner.invoke(main, ["--dry-run", str(video), str(md)])

    assert result.exit_code == 0
    assert "Dry run" in result.output
    assert "Dry Run Video" in result.output
    # Table headers
    assert "File" in result.output
    assert "Title" in result.output
    assert "Privacy" in result.output
    assert "Category" in result.output
    assert "Tags" in result.output
    assert "a, b" in result.output


@patch("yt_upload.cli.load_config")
def test_single_upload_privacy_override(mock_load_config, tmp_path):
    from yt_upload.config import Config

    mock_load_config.return_value = Config()

    video = tmp_path / "test.mp4"
    video.write_bytes(b"\x00" * 100)
    md = tmp_path / "test.md"
    md.write_text("---\ntitle: Test\nprivacy: private\n---\n")

    runner = CliRunner()
    result = runner.invoke(main, ["--dry-run", "--privacy", "public", str(video), str(md)])

    assert result.exit_code == 0
    assert "public" in result.output


@patch("yt_upload.batch.batch_upload")
@patch("yt_upload.batch.scan_directory")
@patch("yt_upload.auth.build_youtube_client")
@patch("yt_upload.cli.load_config")
def test_batch_mode_dispatches(mock_load_config, mock_build, mock_scan, mock_batch, tmp_path):
    from pathlib import Path

    from yt_upload.batch import BatchResult, UploadSuccess
    from yt_upload.config import Config

    mock_load_config.return_value = Config()
    mock_build.return_value = MagicMock()
    mock_scan.return_value = [(Path("a.mp4"), Path("a.md"))]
    mock_batch.return_value = BatchResult(
        successes=[UploadSuccess(filename="a.mp4", video_id="xyz789", url="https://youtu.be/xyz789")],
        failures=[],
    )

    runner = CliRunner()
    result = runner.invoke(main, ["--dir", str(tmp_path)])

    assert result.exit_code == 0
    assert "https://youtu.be/xyz789" in result.output


@patch("yt_upload.cli.load_config")
def test_batch_dry_run(mock_load_config, tmp_path):
    from yt_upload.config import Config

    mock_load_config.return_value = Config()

    video = tmp_path / "clip.mp4"
    video.write_bytes(b"\x00" * 50)
    md = tmp_path / "clip.md"
    md.write_text("---\ntitle: Batch Dry\n---\n")

    runner = CliRunner()
    result = runner.invoke(main, ["--dry-run", "--dir", str(tmp_path)])

    assert result.exit_code == 0
    assert "Dry run" in result.output
    assert "Batch Dry" in result.output
    # Table headers present
    assert "File" in result.output
    assert "Title" in result.output


@patch("yt_upload.cli.load_config")
def test_batch_dry_run_multiple_videos(mock_load_config, tmp_path):
    from yt_upload.config import Config

    mock_load_config.return_value = Config()

    for name in ["alpha", "beta"]:
        (tmp_path / f"{name}.mp4").write_bytes(b"\x00" * 50)
        (tmp_path / f"{name}.md").write_text(f"---\ntitle: Video {name}\ntags: [t1]\n---\n")

    runner = CliRunner()
    result = runner.invoke(main, ["--dry-run", "--dir", str(tmp_path)])

    assert result.exit_code == 0
    assert "2 video(s)" in result.output
    assert "Video alpha" in result.output
    assert "Video beta" in result.output
    assert "t1" in result.output


def test_format_dry_run_table():
    from yt_upload.cli import _format_dry_run_table

    rows = [
        {"File": "a.mp4", "Title": "Hello", "Privacy": "public", "Category": "22", "Tags": "x, y"},
    ]
    table = _format_dry_run_table(rows)
    lines = table.split("\n")
    assert len(lines) == 3  # header, separator, 1 row
    assert "File" in lines[0]
    assert "---" in lines[1]
    assert "a.mp4" in lines[2]
    assert "Hello" in lines[2]


def test_meta_to_row_truncates_long_values():
    from yt_upload.cli import _meta_to_row
    from yt_upload.metadata import VideoMetadata

    meta = VideoMetadata(
        title="A" * 60,
        tags=["tag"] * 20,
        privacy_status="private",
        category_id="22",
    )
    row = _meta_to_row("v.mp4", meta)
    assert len(row["Title"]) == 50
    assert row["Title"].endswith("...")
    assert len(row["Tags"]) == 40
    assert row["Tags"].endswith("...")


@patch("yt_upload.cli.load_config")
def test_single_upload_validation_error(mock_load_config, tmp_path):
    from yt_upload.config import Config

    mock_load_config.return_value = Config()

    video = tmp_path / "test.mp4"
    video.write_bytes(b"\x00" * 100)
    md = tmp_path / "test.md"
    long_title = "x" * 101
    md.write_text(f"---\ntitle: {long_title}\n---\n")

    runner = CliRunner()
    result = runner.invoke(main, [str(video), str(md)])

    assert result.exit_code != 0
    assert "validation" in result.output.lower() or "100 characters" in result.output


# --- Logging configuration tests ---


def test_setup_logging_default_level():
    """Default logging level is INFO."""
    _setup_logging(verbose=False)
    root = logging.getLogger()
    assert root.level == logging.INFO


def test_setup_logging_verbose_level():
    """--verbose sets logging level to DEBUG."""
    _setup_logging(verbose=True)
    root = logging.getLogger()
    assert root.level == logging.DEBUG


def test_setup_logging_format():
    """Log format is [LEVEL] message."""
    _setup_logging(verbose=False)
    root = logging.getLogger()
    handler = root.handlers[0]
    assert handler.formatter._fmt == "[%(levelname)s] %(message)s"


@patch("yt_upload.upload.upload_video", return_value="vid999")
@patch("yt_upload.auth.build_youtube_client")
@patch("yt_upload.cli.load_config")
def test_stdout_only_contains_video_url(mock_load_config, mock_build, mock_upload, tmp_path):
    """Stdout contains only machine-parseable video URL, not log messages."""
    from yt_upload.config import Config

    mock_load_config.return_value = Config()
    mock_build.return_value = MagicMock()

    video = tmp_path / "test.mp4"
    video.write_bytes(b"\x00" * 100)
    md = tmp_path / "test.md"
    md.write_text("---\ntitle: Test Video\n---\n")

    runner = CliRunner()
    result = runner.invoke(main, [str(video), str(md)])

    assert result.exit_code == 0
    # Stdout should contain only the video URL
    assert result.stdout.strip() == "https://youtu.be/vid999"


@patch("yt_upload.cli.load_config")
def test_error_messages_go_to_stderr(mock_load_config):
    """Error messages use logging (stderr), not stdout."""
    mock_load_config.return_value = MagicMock()

    runner = CliRunner()
    result = runner.invoke(main, [])

    assert result.exit_code != 0
    # Stdout should be empty — error goes to stderr via logging
    assert result.stdout.strip() == ""
    assert "Provide VIDEO and METADATA" in result.stderr
