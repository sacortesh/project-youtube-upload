from dataclasses import dataclass, field
from pathlib import Path

import frontmatter

from yt_upload.config import Config


@dataclass
class VideoMetadata:
    title: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    category_id: str = "22"
    privacy_status: str = "private"


ALLOWED_PRIVACY = {"public", "private", "unlisted"}


def validate_metadata(meta: VideoMetadata) -> list[str]:
    """Validate VideoMetadata against YouTube API constraints.

    Returns a list of error strings (empty means valid).
    """
    errors: list[str] = []

    if not meta.title:
        errors.append("title is required")
    elif len(meta.title) > 100:
        errors.append(f"title must be ≤ 100 characters (got {len(meta.title)})")

    if len(meta.description) > 5000:
        errors.append(f"description must be ≤ 5,000 characters (got {len(meta.description)})")

    for i, tag in enumerate(meta.tags):
        if len(tag) > 30:
            errors.append(f"tag {i + 1} ({tag!r}) exceeds 30 characters")

    total_tags_len = sum(len(t) for t in meta.tags)
    if total_tags_len > 500:
        errors.append(f"total tags length must be ≤ 500 characters (got {total_tags_len})")

    if meta.privacy_status not in ALLOWED_PRIVACY:
        errors.append(
            f"privacy must be one of {sorted(ALLOWED_PRIVACY)}, got {meta.privacy_status!r}"
        )

    return errors


def parse_metadata(md_path: str | Path, config: Config) -> VideoMetadata:
    """Parse YAML front-matter from a markdown file into VideoMetadata."""
    md_path = Path(md_path)
    post = frontmatter.load(str(md_path))
    meta = post.metadata

    title = meta.get("title")
    if not title:
        raise ValueError(f"Missing required field 'title' in {md_path}")

    return VideoMetadata(
        title=title,
        description=meta.get("description", ""),
        tags=meta.get("tags", []),
        category_id=str(meta.get("category", "22")),
        privacy_status=meta.get("privacy", config.default_privacy),
    )
