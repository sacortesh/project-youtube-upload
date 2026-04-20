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
