"""Tests for yt_upload.auth — OAuth consent flow and token management."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from yt_upload.auth import SCOPES, authenticate, build_youtube_client, get_credentials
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


# --- get_credentials tests ---


@patch("yt_upload.auth.Credentials.from_authorized_user_file")
def test_get_credentials_loads_valid_token(mock_from_file, tmp_path):
    token_path = tmp_path / "token.json"
    token_path.write_text('{"token": "ok"}')
    config = Config(token_path=str(token_path))

    mock_creds = MagicMock()
    mock_creds.valid = True
    mock_from_file.return_value = mock_creds

    result = get_credentials(config)

    assert result is mock_creds
    mock_from_file.assert_called_once_with(str(token_path), scopes=SCOPES)


@patch("yt_upload.auth.authenticate")
@patch("yt_upload.auth.Request")
@patch("yt_upload.auth.Credentials.from_authorized_user_file")
def test_get_credentials_refreshes_expired_token(
    mock_from_file, mock_request, mock_authenticate, tmp_path
):
    token_path = tmp_path / "token.json"
    token_path.write_text('{"token": "old"}')
    config = Config(token_path=str(token_path))

    mock_creds = MagicMock()
    mock_creds.valid = False
    mock_creds.expired = True
    mock_creds.refresh_token = "refresh_tok"
    mock_creds.to_json.return_value = '{"token": "refreshed"}'
    mock_from_file.return_value = mock_creds

    result = get_credentials(config)

    assert result is mock_creds
    mock_creds.refresh.assert_called_once_with(mock_request.return_value)
    assert token_path.read_text() == '{"token": "refreshed"}'
    mock_authenticate.assert_not_called()


@patch("yt_upload.auth.authenticate")
def test_get_credentials_falls_back_to_oauth_when_no_token(mock_authenticate, tmp_path):
    token_path = tmp_path / "token.json"  # does not exist
    config = Config(token_path=str(token_path))

    mock_new_creds = MagicMock()
    mock_authenticate.return_value = mock_new_creds

    result = get_credentials(config)

    assert result is mock_new_creds
    mock_authenticate.assert_called_once_with(config)


@patch("yt_upload.auth.authenticate")
@patch("yt_upload.auth.Request")
@patch("yt_upload.auth.Credentials.from_authorized_user_file")
def test_get_credentials_falls_back_to_oauth_when_refresh_fails(
    mock_from_file, mock_request, mock_authenticate, tmp_path
):
    token_path = tmp_path / "token.json"
    token_path.write_text('{"token": "old"}')
    config = Config(token_path=str(token_path))

    mock_creds = MagicMock()
    mock_creds.valid = False
    mock_creds.expired = True
    mock_creds.refresh_token = "refresh_tok"
    mock_creds.refresh.side_effect = Exception("refresh failed")
    mock_from_file.return_value = mock_creds

    mock_new_creds = MagicMock()
    mock_authenticate.return_value = mock_new_creds

    result = get_credentials(config)

    assert result is mock_new_creds
    mock_authenticate.assert_called_once_with(config)


# --- build_youtube_client tests ---


@patch("yt_upload.auth.build")
@patch("yt_upload.auth.get_credentials")
def test_build_youtube_client_returns_resource(mock_get_creds, mock_build):
    config = Config()
    mock_creds = MagicMock()
    mock_get_creds.return_value = mock_creds
    mock_resource = MagicMock()
    mock_build.return_value = mock_resource

    result = build_youtube_client(config)

    assert result is mock_resource
    mock_get_creds.assert_called_once_with(config)
    mock_build.assert_called_once_with("youtube", "v3", credentials=mock_creds)


@patch("yt_upload.auth.build")
@patch("yt_upload.auth.get_credentials")
def test_build_youtube_client_propagates_auth_error(mock_get_creds, mock_build):
    config = Config()
    mock_get_creds.side_effect = Exception("auth failed")

    import pytest

    with pytest.raises(Exception, match="auth failed"):
        build_youtube_client(config)
