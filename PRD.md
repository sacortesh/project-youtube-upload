# PRD: YouTube Auto-Upload Script

## Overview
A CLI script that receives an `.mp4` video file and a `.md` metadata file as parameters, connects to a YouTube channel via the YouTube Data API v3, validates credentials/tokens, and uploads the video with title, description, and tags parsed from the markdown file. Supports batch uploads with a one-video-per-minute rate limit.

## Tech Stack
- **Language:** Python 3.11+
- **Package manager:** uv (with `pyproject.toml`)
- **YouTube API:** `google-api-python-client`, `google-auth-oauthlib`
- **CLI framework:** `click`
- **Metadata parsing:** `python-frontmatter` (YAML front-matter in `.md` files)
- **Config:** YAML via `PyYAML`
- **Testing:** `pytest`, `pytest-bdd` (Gherkin features in `bdd/`)
- **Logging:** Python `logging` module

## Phases & Tasks

### Phase 1: Project Setup & Configuration

- [ ] **1.1 Initialize `pyproject.toml` and project layout**
  Create `pyproject.toml` with project metadata, dependencies (`google-api-python-client`, `google-auth-oauthlib`, `click`, `python-frontmatter`, `PyYAML`), and dev dependencies (`pytest`, `pytest-bdd`). Create package directory `yt_upload/` with `__init__.py`. Add a `[project.scripts]` entry point `yt-upload = "yt_upload.cli:main"`.
  _Done when:_ `uv sync` succeeds and `yt-upload --help` prints usage.

- [ ] **1.2 Create config schema and loader**
  Create `yt_upload/config.py`. Define a YAML config file schema (`config.yaml`) with keys: `client_secrets_path` (default `client_secret.json`), `token_path` (default `token.json`), `default_privacy` (default `private`), `rate_limit_seconds` (default `60`). Write a `load_config(path)` function that reads the file and returns a dataclass/dict with defaults for missing keys.
  _Done when:_ Config loads from file, falls back to defaults when file is absent.

- [ ] **1.3 Add `.gitignore` and secrets documentation**
  Add `.gitignore` entries for: `client_secret.json`, `token.json`, `config.yaml`, `*.pyc`, `__pycache__/`, `.venv/`, `dist/`. Add a brief `SETUP.md` documenting how to obtain OAuth credentials from Google Cloud Console and where to place `client_secret.json`.
  _Done when:_ Secrets files are git-ignored; setup instructions exist.

### Phase 2: Authentication & Credential Management

- [ ] **2.1 Implement OAuth 2.0 consent flow**
  Create `yt_upload/auth.py`. Implement `authenticate(config) -> Credentials` that: loads `client_secret.json`, runs `InstalledAppFlow.from_client_secrets_file()` with scope `youtube.upload`, saves the resulting credentials (including refresh token) to `token.json`.
  _Done when:_ Running the flow opens browser, user consents, token file is saved.

- [ ] **2.2 Implement token load and auto-refresh**
  In `auth.py`, implement `get_credentials(config) -> Credentials` that: loads `token.json` if it exists, checks `credentials.expired`, calls `credentials.refresh(Request())` if expired, saves refreshed token back to disk. Falls back to full OAuth flow (2.1) if no token exists or refresh fails.
  _Done when:_ Subsequent runs skip browser consent and silently refresh.

- [ ] **2.3 Build authenticated YouTube API client**
  In `auth.py`, implement `build_youtube_client(config) -> Resource` that calls `get_credentials()` and returns `googleapiclient.discovery.build("youtube", "v3", credentials=creds)`.
  _Done when:_ Client object is returned and can call `channels().list(part="id", mine=True).execute()` without error.

- [ ] **2.4 Add `--check` credential health-check command**
  In the CLI, add a `--check` flag that runs `build_youtube_client()`, calls `channels.list(part="snippet", mine=True)`, and prints the channel name + "Credentials OK" or a clear error message.
  _Done when:_ `yt-upload --check` reports channel name or actionable error.

### Phase 3: Markdown Metadata Parser

- [ ] **3.1 Define and document metadata schema**
  Document the expected `.md` format in `SETUP.md`. Required fields: `title`. Optional fields: `description` (default empty), `tags` (default `[]`), `category` (default `22` = People & Blogs), `privacy` (default from config, one of `public`/`private`/`unlisted`). Format: YAML front-matter delimited by `---`.

  Example:
  ```markdown
  ---
  title: "My Video Title"
  description: "A description"
  tags: [tag1, tag2]
  category: 22
  privacy: unlisted
  ---
  ```
  _Done when:_ Schema is documented with examples.

- [ ] **3.2 Implement metadata parser**
  Create `yt_upload/metadata.py`. Implement `parse_metadata(md_path, config) -> VideoMetadata` that uses `python-frontmatter` to extract YAML front-matter, returns a `VideoMetadata` dataclass with fields: `title`, `description`, `tags`, `category_id`, `privacy_status`. Apply defaults from config for missing optional fields.
  _Done when:_ Parser returns correct `VideoMetadata` for a sample `.md` file.

- [ ] **3.3 Add metadata validation**
  In `metadata.py`, implement `validate_metadata(meta: VideoMetadata) -> list[str]` that checks: `title` is present and ≤ 100 chars, `description` ≤ 5,000 chars, each tag ≤ 30 chars, total tags ≤ 500, `privacy` is one of the allowed values. Returns a list of error strings (empty = valid).
  _Done when:_ Invalid metadata produces clear, specific error messages.

### Phase 4: Single Video Upload

- [ ] **4.1 Implement resumable video upload**
  Create `yt_upload/upload.py`. Implement `upload_video(youtube_client, video_path, metadata: VideoMetadata) -> str` that calls `youtube.videos().insert()` with `MediaFileUpload(video_path, resumable=True)` and `snippet`/`status` parts from metadata. Returns the video ID on success.
  _Done when:_ A single video uploads successfully and returns its YouTube video ID.

- [ ] **4.2 Add upload progress callback**
  In `upload.py`, add a progress callback that prints percentage and bytes sent to stderr during each resumable upload chunk (via `next_chunk()` loop). Use `\r` carriage return for in-place updates.
  _Done when:_ Upload shows live progress like `Uploading: 45% (12.3 MB / 27.4 MB)`.

- [ ] **4.3 Handle upload errors with retry**
  In `upload.py`, wrap the upload loop with retry logic: on `HttpError` 5xx or 403 (rate limit), retry up to 5 times with exponential backoff (1s, 2s, 4s, 8s, 16s). On permanent errors (4xx except 403), raise immediately with a clear message. Log each retry attempt.
  _Done when:_ Transient errors are retried; permanent errors fail fast with explanation.

### Phase 5: Batch Upload & Rate Limiting

- [ ] **5.1 Implement directory scanner for file pairs**
  Create `yt_upload/batch.py`. Implement `scan_directory(dir_path) -> list[tuple[Path, Path]]` that finds `.mp4` files, matches each to a `.md` file with the same stem (e.g., `video1.mp4` ↔ `video1.md`). Sorts by filename. Warns on unmatched files.
  _Done when:_ Scanner returns sorted pairs and logs warnings for orphan files.

- [ ] **5.2 Implement rate limiter**
  In `batch.py`, implement `RateLimiter` class that enforces a minimum interval (from config, default 60s) between calls. Uses `time.sleep()` for the remaining wait time. Skips wait if enough time has already elapsed.
  _Done when:_ Consecutive uploads are spaced at least `rate_limit_seconds` apart.

- [ ] **5.3 Implement batch upload orchestrator**
  In `batch.py`, implement `batch_upload(youtube_client, pairs, config) -> BatchResult` that iterates over file pairs, parses metadata, validates, uploads with rate limiting, and collects results. `BatchResult` contains lists of successes (video ID + URL) and failures (filename + error).
  _Done when:_ Batch processes all pairs, respects rate limit, returns structured results.

- [ ] **5.4 Add batch progress and summary output**
  Print per-video status to stderr: `[1/5] Uploading video1.mp4... done (video_id)` or `... FAILED (error)`. After all uploads, print a summary: `Batch complete: 4 succeeded, 1 failed` followed by video URLs for successes and error details for failures.
  _Done when:_ Batch output clearly shows progress and final summary.

### Phase 6: CLI Interface & UX

- [ ] **6.1 Build CLI entry point with `click`**
  Create `yt_upload/cli.py`. Implement `main()` using `click`: `yt-upload <video> <metadata>` for single upload, `yt-upload --dir <path>` for batch, `--check` for credential check. Add `--privacy` override, `--config` path, `--verbose` flag.
  _Done when:_ `yt-upload --help` shows all options; single and batch modes dispatch correctly.

- [ ] **6.2 Add dry-run mode**
  Add `--dry-run` flag. When set: parse metadata, validate, check credentials (if `--check` too), print what would be uploaded (filename, title, privacy, tags) in a formatted table — but skip actual API upload calls.
  _Done when:_ `yt-upload --dry-run video.mp4 meta.md` prints metadata summary without uploading.

- [ ] **6.3 Configure logging**
  Set up Python `logging`: INFO level by default, DEBUG when `--verbose` is passed. Log to stderr. Keep stdout reserved for machine-parseable output (video IDs/URLs, one per line). Format: `[LEVEL] message`.
  _Done when:_ Info logs go to stderr; stdout only contains video IDs/URLs.

### Phase 7: Testing

- [ ] **7.1 Unit tests — config loader**
  Test `load_config()`: loads valid YAML, applies defaults for missing keys, handles missing file gracefully.
  _Done when:_ ≥ 3 test cases pass.

- [ ] **7.2 Unit tests — metadata parser**
  Test `parse_metadata()` and `validate_metadata()`: valid front-matter, missing title, oversized title, oversized description, too many tags, tag too long, empty file, missing front-matter, default values.
  _Done when:_ ≥ 8 test cases pass.

- [ ] **7.3 Unit tests — auth module**
  Mock `google.oauth2` and `google_auth_oauthlib`. Test: token load from file, token refresh when expired, fallback to full flow when no token, `build_youtube_client` returns Resource.
  _Done when:_ ≥ 4 test cases pass.

- [ ] **7.4 Unit tests — upload logic**
  Mock YouTube API client. Test: successful upload returns video ID, retry on 5xx, retry on 403, fail on 4xx, progress callback is invoked.
  _Done when:_ ≥ 5 test cases pass.

- [ ] **7.5 Unit tests — batch logic**
  Test `scan_directory()`: matched pairs, orphan files warning, empty directory. Test `RateLimiter`: enforces interval. Test `batch_upload()`: mixed success/failure results.
  _Done when:_ ≥ 5 test cases pass.

- [ ] **7.6 BDD tests — end-to-end scenarios**
  Write Gherkin features in `bdd/`. Scenarios: single upload happy path, batch upload, invalid credentials error, malformed metadata error, dry-run output, `--check` output. Use mocked YouTube API.
  _Done when:_ ≥ 6 scenarios pass in `pytest-bdd`.

## Dependency Graph

```
Phase 1 (Setup)
  ├─→ Phase 2 (Auth)  ─────────┐
  └─→ Phase 3 (Parser) ────────┤
                                ▼
                       Phase 4 (Upload) ──→ Phase 5 (Batch)
                                │                  │
                                ▼                  ▼
                          Phase 6 (CLI — wires all phases together)
                                │
                                ▼
                          Phase 7 (Testing — covers all phases)
```

**Notes:**
- Phases 2 and 3 can be built in parallel after Phase 1.
- Phase 4 requires both 2 (auth) and 3 (parser).
- Phase 6 (CLI) should be scaffolded early in Phase 1 (task 1.1) so the entry point exists, then fleshed out in Phase 6.
- Phase 7 tasks can run incrementally after each phase, but are grouped here for clarity.
