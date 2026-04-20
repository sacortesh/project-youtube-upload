from pathlib import Path

import pytest

from yt_upload.config import Config
from yt_upload.metadata import parse_metadata, validate_metadata, VideoMetadata


@pytest.fixture
def config():
    return Config(default_privacy="private")


def _write_md(tmp_path: Path, front_matter: str) -> Path:
    p = tmp_path / "video.md"
    p.write_text(f"---\n{front_matter}---\n")
    return p


def test_parse_complete_metadata(tmp_path, config):
    md = _write_md(tmp_path, 'title: "My Video"\ndescription: "A desc"\ntags: [a, b]\ncategory: 24\nprivacy: unlisted\n')
    result = parse_metadata(md, config)
    assert result.title == "My Video"
    assert result.description == "A desc"
    assert result.tags == ["a", "b"]
    assert result.category_id == "24"
    assert result.privacy_status == "unlisted"


def test_parse_title_only_applies_defaults(tmp_path, config):
    md = _write_md(tmp_path, 'title: "Minimal"\n')
    result = parse_metadata(md, config)
    assert result.title == "Minimal"
    assert result.description == ""
    assert result.tags == []
    assert result.category_id == "22"
    assert result.privacy_status == "private"


def test_privacy_defaults_to_config_value(tmp_path):
    cfg = Config(default_privacy="unlisted")
    md = _write_md(tmp_path, 'title: "Test"\n')
    result = parse_metadata(md, cfg)
    assert result.privacy_status == "unlisted"


def test_missing_title_raises(tmp_path, config):
    md = _write_md(tmp_path, 'description: "No title here"\n')
    with pytest.raises(ValueError, match="Missing required field 'title'"):
        parse_metadata(md, config)


def test_empty_frontmatter_raises(tmp_path, config):
    md = tmp_path / "empty.md"
    md.write_text("---\n---\nJust body content.\n")
    with pytest.raises(ValueError, match="Missing required field 'title'"):
        parse_metadata(md, config)


def test_category_stored_as_string(tmp_path, config):
    md = _write_md(tmp_path, 'title: "Cat"\ncategory: 10\n')
    result = parse_metadata(md, config)
    assert result.category_id == "10"
    assert isinstance(result.category_id, str)


def test_tags_as_yaml_list(tmp_path, config):
    md = _write_md(tmp_path, 'title: "Tags"\ntags:\n  - one\n  - two\n  - three\n')
    result = parse_metadata(md, config)
    assert result.tags == ["one", "two", "three"]


def test_description_with_multiline(tmp_path, config):
    md = _write_md(tmp_path, 'title: "Multi"\ndescription: "Line1\\nLine2"\n')
    result = parse_metadata(md, config)
    assert result.title == "Multi"
    assert "Line1" in result.description


# --- validate_metadata tests ---


def test_validate_valid_metadata():
    meta = VideoMetadata(title="Good Title", tags=["a", "b"], privacy_status="public")
    assert validate_metadata(meta) == []


def test_validate_empty_title():
    meta = VideoMetadata(title="")
    errors = validate_metadata(meta)
    assert any("title" in e for e in errors)


def test_validate_title_too_long():
    meta = VideoMetadata(title="x" * 101)
    errors = validate_metadata(meta)
    assert any("title" in e and "100" in e for e in errors)


def test_validate_description_too_long():
    meta = VideoMetadata(title="OK", description="x" * 5001)
    errors = validate_metadata(meta)
    assert any("description" in e for e in errors)


def test_validate_tag_too_long():
    meta = VideoMetadata(title="OK", tags=["short", "x" * 31])
    errors = validate_metadata(meta)
    assert any("tag" in e and "30" in e for e in errors)


def test_validate_total_tags_too_long():
    meta = VideoMetadata(title="OK", tags=["a" * 26] * 20)  # 520 chars
    errors = validate_metadata(meta)
    assert any("tags" in e and "500" in e for e in errors)


def test_validate_invalid_privacy():
    meta = VideoMetadata(title="OK", privacy_status="bogus")
    errors = validate_metadata(meta)
    assert any("privacy" in e for e in errors)


def test_validate_multiple_errors():
    meta = VideoMetadata(title="", description="x" * 5001, privacy_status="nope")
    errors = validate_metadata(meta)
    assert len(errors) >= 3
