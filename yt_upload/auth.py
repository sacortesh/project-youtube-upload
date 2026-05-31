"""OAuth 2.0 authentication for the YouTube Data API v3."""

import logging
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from yt_upload.config import Config

SCOPES = ["https://www.googleapis.com/auth/youtube"]

logger = logging.getLogger(__name__)


def _save_credentials(credentials: Credentials, token_path: str) -> None:
    """Write credentials to disk as JSON."""
    Path(token_path).write_text(credentials.to_json())


def authenticate(config: Config) -> Credentials:
    """Run the full OAuth consent flow, save the token, and return credentials."""
    flow = InstalledAppFlow.from_client_secrets_file(
        config.client_secrets_path, scopes=SCOPES
    )
    credentials = flow.run_local_server(port=0, prompt="select_account")
    _save_credentials(credentials, config.token_path)
    return credentials


def get_credentials(config: Config) -> Credentials:
    """Load credentials from token file, refreshing or re-authenticating as needed.

    1. If a token file exists, load it.
    2. If the loaded credentials are expired but have a refresh token, refresh them.
    3. If no token file exists or refresh fails, run the full OAuth flow.
    """
    token_path = Path(config.token_path)

    if token_path.exists():
        credentials = Credentials.from_authorized_user_file(
            str(token_path), scopes=SCOPES
        )
        if credentials.valid:
            logger.debug("Loaded valid credentials from %s", token_path)
            return credentials

        if credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(Request())
                _save_credentials(credentials, config.token_path)
                logger.debug("Refreshed expired credentials")
                return credentials
            except Exception:
                logger.warning("Token refresh failed, falling back to OAuth flow")

    return authenticate(config)


def list_channels(youtube_client) -> list[dict]:
    """Return all YouTube channels accessible to the authenticated user."""
    response = youtube_client.channels().list(part="snippet", mine=True).execute()
    return response.get("items", [])


def build_youtube_client(config: Config):
    """Return an authenticated YouTube Data API v3 service resource."""
    credentials = get_credentials(config)
    return build("youtube", "v3", credentials=credentials)
