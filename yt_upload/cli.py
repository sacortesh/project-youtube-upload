import logging
import sys

import click

from yt_upload.config import load_config


@click.command()
@click.argument("video", required=False, type=click.Path(exists=False))
@click.argument("metadata", required=False, type=click.Path(exists=False))
@click.option("--dir", "directory", type=click.Path(exists=True), help="Directory for batch upload.")
@click.option("--check", is_flag=True, help="Check YouTube credentials.")
@click.option("--privacy", type=click.Choice(["public", "private", "unlisted"]), help="Override privacy setting.")
@click.option("--config", "config_path", type=click.Path(exists=True), help="Path to config.yaml.")
@click.option("--dry-run", is_flag=True, help="Show what would be uploaded without uploading.")
@click.option("--verbose", is_flag=True, help="Enable debug logging.")
def main(video, metadata, directory, check, privacy, config_path, dry_run, verbose):
    """Upload videos to YouTube from the command line."""
    _setup_logging(verbose)

    config = load_config(config_path)

    if check:
        _check_credentials(config)
        return

    if directory:
        _batch_mode(config, directory, privacy, dry_run)
    elif video and metadata:
        _single_mode(config, video, metadata, privacy, dry_run)
    else:
        click.echo("Error: Provide VIDEO and METADATA arguments, or use --dir for batch mode.", err=True)
        raise SystemExit(1)


def _setup_logging(verbose: bool) -> None:
    """Configure logging to stderr with appropriate level."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="[%(levelname)s] %(message)s",
        stream=sys.stderr,
    )


def _check_credentials(config) -> None:
    """Verify credentials by fetching the authenticated channel name."""
    from yt_upload.auth import build_youtube_client

    try:
        youtube = build_youtube_client(config)
        response = youtube.channels().list(part="snippet", mine=True).execute()
        items = response.get("items", [])
        if not items:
            click.echo("Error: No channel found for the authenticated account.", err=True)
            raise SystemExit(1)
        channel_name = items[0]["snippet"]["title"]
        click.echo(f"{channel_name} — Credentials OK")
    except SystemExit:
        raise
    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(1)


def _single_mode(config, video_path: str, metadata_path: str, privacy_override: str | None, dry_run: bool) -> None:
    """Handle single video upload."""
    from pathlib import Path

    from yt_upload.metadata import parse_metadata, validate_metadata

    video = Path(video_path)
    if not video.exists():
        click.echo(f"Error: Video file not found: {video_path}", err=True)
        raise SystemExit(1)

    md = Path(metadata_path)
    if not md.exists():
        click.echo(f"Error: Metadata file not found: {metadata_path}", err=True)
        raise SystemExit(1)

    meta = parse_metadata(md, config)
    if privacy_override:
        meta.privacy_status = privacy_override

    errors = validate_metadata(meta)
    if errors:
        click.echo("Metadata validation errors:", err=True)
        for err in errors:
            click.echo(f"  - {err}", err=True)
        raise SystemExit(1)

    if dry_run:
        _print_dry_run_single(video, meta)
        return

    from yt_upload.auth import build_youtube_client
    from yt_upload.upload import upload_video

    youtube = build_youtube_client(config)
    video_id = upload_video(youtube, video, meta)
    click.echo(f"https://youtu.be/{video_id}")


def _batch_mode(config, directory: str, privacy_override: str | None, dry_run: bool) -> None:
    """Handle batch upload from a directory."""
    from yt_upload.batch import batch_upload, scan_directory
    from yt_upload.metadata import parse_metadata, validate_metadata

    pairs = scan_directory(directory)
    if not pairs:
        click.echo("No video/metadata pairs found in directory.", err=True)
        raise SystemExit(1)

    if dry_run:
        _print_dry_run_batch(pairs, config, privacy_override)
        return

    from yt_upload.auth import build_youtube_client

    youtube = build_youtube_client(config)

    # Apply privacy override to config if specified
    if privacy_override:
        config.default_privacy = privacy_override

    result = batch_upload(youtube, pairs, config)

    # Output video URLs to stdout
    for success in result.successes:
        click.echo(f"https://youtu.be/{success.video_id}")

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
    click.echo("Dry run — would upload:", err=True)
    click.echo("", err=True)
    row = _meta_to_row(str(video_path.name), meta)
    click.echo(_format_dry_run_table([row]), err=True)


def _print_dry_run_batch(pairs, config, privacy_override) -> None:
    """Print dry-run info for a batch upload as a formatted table."""
    from yt_upload.metadata import parse_metadata

    click.echo(f"Dry run — would upload {len(pairs)} video(s):", err=True)
    click.echo("", err=True)

    rows = []
    for video_path, md_path in pairs:
        try:
            meta = parse_metadata(md_path, config)
            if privacy_override:
                meta.privacy_status = privacy_override
            rows.append(_meta_to_row(video_path.name, meta))
        except Exception as exc:
            rows.append({"File": video_path.name, "Title": f"ERROR: {exc}", "Privacy": "", "Category": "", "Tags": ""})

    click.echo(_format_dry_run_table(rows), err=True)
