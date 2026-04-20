# Progress

## Completed Tasks
- [x] **1.1 Initialize `pyproject.toml` and project layout** — pyproject.toml with all deps, yt_upload/ package, CLI entry point wired up. `uv sync` and `yt-upload --help` work.
- [x] **1.2 Create config schema and loader** — `Config` dataclass + `load_config()` in `yt_upload/config.py`. Reads YAML, applies defaults for missing keys or absent file.

## Test Counts
| Type | Count |
|------|-------|
| Unit |   4   |
| BDD  |   0   |
