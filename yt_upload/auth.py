"""OAuth 2.0 authentication for the YouTube Data API v3."""

from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from yt_upload.config import Config

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def authenticate(config: Config) -> Credentials:
    """Run the full OAuth consent flow, save the token, and return credentials."""
    flow = InstalledAppFlow.from_client_secrets_file(
        config.client_secrets_path, scopes=SCOPES
    )
    credentials = flow.run_local_server(port=0)

    token_path = Path(config.token_path)
    token_path.write_text(credentials.to_json())

    return credentials
