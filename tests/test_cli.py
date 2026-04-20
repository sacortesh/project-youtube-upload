"""Tests for the --check credential health-check command."""

from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from yt_upload.cli import main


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
