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
    if check:
        _check_credentials(config_path)
        return

    click.echo("yt-upload: not yet implemented")


def _check_credentials(config_path):
    """Verify credentials by fetching the authenticated channel name."""
    from yt_upload.auth import build_youtube_client

    config = load_config(config_path)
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
