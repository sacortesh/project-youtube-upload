import click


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
    click.echo("yt-upload: not yet implemented")
