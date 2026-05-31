"""Playlist management: find, create, and populate YouTube playlists."""

import logging

logger = logging.getLogger(__name__)

_PAGE_SIZE = 50


def _iter_playlists(youtube_client):
    """Yield all playlist items for the authenticated user."""
    request = youtube_client.playlists().list(
        part="snippet", mine=True, maxResults=_PAGE_SIZE
    )
    while request:
        response = request.execute()
        yield from response.get("items", [])
        request = youtube_client.playlists().list_next(request, response)


def find_playlist(youtube_client, source: str) -> str | None:
    """Return the playlist ID whose title contains *source* (case-insensitive), or None."""
    needle = source.lower()
    for playlist in _iter_playlists(youtube_client):
        title = playlist["snippet"]["title"].lower()
        if needle in title:
            logger.info("Found existing playlist: %s (%s)", playlist["snippet"]["title"], playlist["id"])
            return playlist["id"]
    return None


def create_playlist(youtube_client, title: str) -> str:
    """Create a new public playlist and return its ID."""
    response = youtube_client.playlists().insert(
        part="snippet,status",
        body={
            "snippet": {"title": title},
            "status": {"privacyStatus": "public"},
        },
    ).execute()
    playlist_id = response["id"]
    logger.info("Created playlist: %s (%s)", title, playlist_id)
    return playlist_id


def find_or_create_playlist(youtube_client, source: str) -> str:
    """Return an existing playlist matching *source*, or create one."""
    playlist_id = find_playlist(youtube_client, source)
    if playlist_id:
        return playlist_id
    return create_playlist(youtube_client, source)


def add_video_to_playlist(youtube_client, playlist_id: str, video_id: str) -> None:
    """Append a video to a playlist."""
    youtube_client.playlistItems().insert(
        part="snippet",
        body={
            "snippet": {
                "playlistId": playlist_id,
                "resourceId": {
                    "kind": "youtube#video",
                    "videoId": video_id,
                },
            }
        },
    ).execute()
    logger.debug("Added video %s to playlist %s", video_id, playlist_id)
