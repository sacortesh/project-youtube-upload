import logging
import sys

import click

from yt_upload.config import load_config

logger = logging.getLogger(__name__)


@click.command()
@click.argument("video", required=False, type=click.Path(exists=False))
@click.argument("metadata", required=False, type=click.Path(exists=False))
@click.option("--dir", "directory", type=click.Path(exists=True), help="Directory for batch upload.")
@click.option("--limit", type=int, default=0, help="Max videos to upload in this run (0 = no limit).")
@click.option("--check", is_flag=True, help="Check YouTube credentials.")
@click.option("--select-channel", is_flag=True, help="Interactively select which channel to upload to.")
@click.option("--privacy", type=click.Choice(["public", "private", "unlisted"]), help="Override privacy setting.")
@click.option("--config", "config_path", type=click.Path(exists=True), help="Path to config.yaml.")
@click.option("--dry-run", is_flag=True, help="Show what would be uploaded without uploading.")
@click.option("--verbose", is_flag=True, help="Enable debug logging.")
def main(video, metadata, directory, check, select_channel, limit, privacy, config_path, dry_run, verbose):
    """Upload videos to YouTube from the command line."""
    _setup_logging(verbose)

    config = load_config(config_path)

    if check:
        _check_credentials(config)
        return

    if select_channel:
        from yt_upload.auth import build_youtube_client
        youtube = build_youtube_client(config)
        _select_channel(youtube, config, config_path or "config.yaml")
        return

    if directory:
        _batch_mode(config, directory, privacy, dry_run, limit)
    elif video and metadata:
        _single_mode(config, video, metadata, privacy, dry_run)
    else:
        logger.error("Provide VIDEO and METADATA arguments, or use --dir for batch mode.")
        raise SystemExit(1)


def _setup_logging(verbose: bool) -> None:
    """Configure logging to stderr with appropriate level."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="[%(levelname)s] %(message)s",
        stream=sys.stderr,
        force=True,
    )


def _check_credentials(config) -> None:
    """Verify credentials by fetching the authenticated channel name."""
    from yt_upload.auth import build_youtube_client, list_channels

    try:
        youtube = build_youtube_client(config)
        channels = list_channels(youtube)
        if not channels:
            logger.error("No channel found for the authenticated account.")
            raise SystemExit(1)
        for ch in channels:
            marker = " *" if ch["id"] == config.channel_id else ""
            click.echo(f"{ch['snippet']['title']} ({ch['id']}){marker}")
        if config.channel_id:
            click.echo("Credentials OK")
        else:
            click.echo("No channel selected — run with --select-channel to pick one.")
    except SystemExit:
        raise
    except Exception as exc:
        logger.error("%s", exc)
        raise SystemExit(1)


def _select_channel(youtube_client, config, config_path: str) -> None:
    """Interactively select a channel and persist it to config."""
    from yt_upload.auth import list_channels
    from yt_upload.config import save_config

    channels = list_channels(youtube_client)
    if not channels:
        logger.error("No channels found for the authenticated account.")
        raise SystemExit(1)

    click.echo("Available channels:")
    for i, ch in enumerate(channels):
        click.echo(f"  [{i + 1}] {ch['snippet']['title']} ({ch['id']})")

    choice = click.prompt("Select channel", type=click.IntRange(1, len(channels)))
    selected = channels[choice - 1]
    config.channel_id = selected["id"]
    save_config(config, config_path or "config.yaml")
    click.echo(f"Channel set to: {selected['snippet']['title']} ({selected['id']})")


def _resolve_channel(youtube_client, config) -> str:
    """Return the active channel name, warning if none is configured."""
    from yt_upload.auth import list_channels

    channels = list_channels(youtube_client)
    if not channels:
        return "unknown"

    if config.channel_id:
        for ch in channels:
            if ch["id"] == config.channel_id:
                return ch["snippet"]["title"]
        logger.warning("Configured channel_id not found among authenticated channels.")

    return channels[0]["snippet"]["title"]


def _single_mode(config, video_path: str, metadata_path: str, privacy_override: str | None, dry_run: bool) -> None:
    """Handle single video upload."""
    from pathlib import Path

    from yt_upload.metadata import parse_metadata, validate_metadata

    video = Path(video_path)
    if not video.exists():
        logger.error("Video file not found: %s", video_path)
        raise SystemExit(1)

    md = Path(metadata_path)
    if not md.exists():
        logger.error("Metadata file not found: %s", metadata_path)
        raise SystemExit(1)

    meta = parse_metadata(md, config)
    if privacy_override:
        meta.privacy_status = privacy_override

    errors = validate_metadata(meta)
    if errors:
        logger.error("Metadata validation errors:")
        for err in errors:
            logger.error("  - %s", err)
        raise SystemExit(1)

    if dry_run:
        _print_dry_run_single(video, meta)
        return

    from yt_upload.auth import build_youtube_client
    from yt_upload.upload import upload_video

    youtube = build_youtube_client(config)
    channel_name = _resolve_channel(youtube, config)
    logger.info("Uploading to channel: %s", channel_name)
    video_id = upload_video(youtube, video, meta)
    click.echo(f"https://youtu.be/{video_id}")

    if meta.source:
        from yt_upload.playlist import add_video_to_playlist, find_or_create_playlist
        try:
            playlist_id = find_or_create_playlist(youtube, meta.source)
            add_video_to_playlist(youtube, playlist_id, video_id)
            click.echo(f"https://www.youtube.com/playlist?list={playlist_id}")
        except Exception as exc:
            logger.error("Playlist update failed: %s", exc)


def _batch_mode(config, directory: str, privacy_override: str | None, dry_run: bool, limit: int = 0) -> None:
    """Handle batch upload from a directory."""
    from yt_upload.batch import batch_upload, scan_directory
    from yt_upload.metadata import parse_metadata, validate_metadata

    pairs = scan_directory(directory)
    if not pairs:
        logger.error("No video/metadata pairs found in directory.")
        raise SystemExit(1)

    if dry_run:
        _print_dry_run_batch(pairs, config, privacy_override)
        return

    from yt_upload.auth import build_youtube_client

    youtube = build_youtube_client(config)
    channel_name = _resolve_channel(youtube, config)
    logger.info("Uploading to channel: %s", channel_name)

    # Apply privacy override to config if specified
    if privacy_override:
        config.default_privacy = privacy_override

    result = batch_upload(youtube, pairs, config, limit=limit)

    # Output video URLs to stdout
    for success in result.successes:
        click.echo(f"https://youtu.be/{success.video_id}")

    if result.playlist_id:
        click.echo(f"https://www.youtube.com/playlist?list={result.playlist_id}")

    if result.failures:
        raise SystemExit(1)


def _format_dry_run_table(rows: list[dict]) -> str:
    """Format dry-run rows as an aligned table.

    Each row is a dict with keys: File, Title, Privacy, Category, Tags.
    """
    columns = ["File", "Title", "Privacy", "Category", "Tags"]
    # Compute column widths
    widths = {col: len(col) for col in columns}
    for row in rows:
        for col in columns:
            widths[col] = max(widths[col], len(str(row.get(col, ""))))

    # Build header
    header = "  ".join(col.ljust(widths[col]) for col in columns)
    separator = "  ".join("-" * widths[col] for col in columns)
    lines = [header, separator]

    for row in rows:
        line = "  ".join(str(row.get(col, "")).ljust(widths[col]) for col in columns)
        lines.append(line)

    return "\n".join(lines)


def _meta_to_row(filename: str, meta) -> dict:
    """Convert a VideoMetadata to a table row dict."""
    title = meta.title
    if len(title) > 50:
        title = title[:47] + "..."
    tags = ", ".join(meta.tags)
    if len(tags) > 40:
        tags = tags[:37] + "..."
    return {
        "File": filename,
        "Title": title,
        "Privacy": meta.privacy_status,
        "Category": meta.category_id,
        "Tags": tags,
    }


def _print_dry_run_single(video_path, meta) -> None:
    """Print dry-run info for a single upload as a formatted table."""
    logger.info("Dry run — would upload:")
    logger.info("")
    row = _meta_to_row(str(video_path.name), meta)
    for line in _format_dry_run_table([row]).split("\n"):
        logger.info(line)


def _print_dry_run_batch(pairs, config, privacy_override) -> None:
    """Print dry-run info for a batch upload as a formatted table."""
    from yt_upload.metadata import parse_metadata

    logger.info("Dry run — would upload %d video(s):", len(pairs))
    logger.info("")

    rows = []
    for video_path, md_path in pairs:
        try:
            meta = parse_metadata(md_path, config)
            if privacy_override:
                meta.privacy_status = privacy_override
            rows.append(_meta_to_row(video_path.name, meta))
        except Exception as exc:
            rows.append({"File": video_path.name, "Title": f"ERROR: {exc}", "Privacy": "", "Category": "", "Tags": ""})

    for line in _format_dry_run_table(rows).split("\n"):
        logger.info(line)
