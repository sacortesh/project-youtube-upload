"""Tests for yt_upload.auth — OAuth consent flow."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from yt_upload.auth import SCOPES, authenticate
from yt_upload.config import Config


@patch("yt_upload.auth.InstalledAppFlow.from_client_secrets_file")
def test_authenticate_returns_credentials(mock_from_file, tmp_path):
    token_path = tmp_path / "token.json"
    config = Config(client_secrets_path="secret.json", token_path=str(token_path))

    mock_creds = MagicMock()
    mock_creds.to_json.return_value = '{"token": "abc"}'
    mock_flow = MagicMock()
    mock_flow.run_local_server.return_value = mock_creds
    mock_from_file.return_value = mock_flow

    result = authenticate(config)

    assert result is mock_creds


@patch("yt_upload.auth.InstalledAppFlow.from_client_secrets_file")
def test_authenticate_saves_token_to_disk(mock_from_file, tmp_path):
    token_path = tmp_path / "token.json"
    config = Config(client_secrets_path="secret.json", token_path=str(token_path))

    mock_creds = MagicMock()
    mock_creds.to_json.return_value = '{"token": "abc"}'
    mock_flow = MagicMock()
    mock_flow.run_local_server.return_value = mock_creds
    mock_from_file.return_value = mock_flow

    authenticate(config)

    assert token_path.exists()
    assert token_path.read_text() == '{"token": "abc"}'


@patch("yt_upload.auth.InstalledAppFlow.from_client_secrets_file")
def test_authenticate_uses_configured_secrets_path(mock_from_file, tmp_path):
    token_path = tmp_path / "token.json"
    config = Config(client_secrets_path="my_secret.json", token_path=str(token_path))

    mock_creds = MagicMock()
    mock_creds.to_json.return_value = "{}"
    mock_flow = MagicMock()
    mock_flow.run_local_server.return_value = mock_creds
    mock_from_file.return_value = mock_flow

    authenticate(config)

    mock_from_file.assert_called_once_with("my_secret.json", scopes=SCOPES)


@patch("yt_upload.auth.InstalledAppFlow.from_client_secrets_file")
def test_authenticate_requests_upload_scope(mock_from_file, tmp_path):
    token_path = tmp_path / "token.json"
    config = Config(token_path=str(token_path))

    mock_creds = MagicMock()
    mock_creds.to_json.return_value = "{}"
    mock_flow = MagicMock()
    mock_flow.run_local_server.return_value = mock_creds
    mock_from_file.return_value = mock_flow

    authenticate(config)

    _, kwargs = mock_from_file.call_args
    assert "https://www.googleapis.com/auth/youtube.upload" in kwargs["scopes"]
