# Progress

## Completed Tasks
- [x] **1.1 Initialize `pyproject.toml` and project layout** — pyproject.toml with all deps, yt_upload/ package, CLI entry point wired up. `uv sync` and `yt-upload --help` work.
- [x] **1.2 Create config schema and loader** — `Config` dataclass + `load_config()` in `yt_upload/config.py`. Reads YAML, applies defaults for missing keys or absent file.
- [x] **1.3 Add `.gitignore` and secrets documentation** — `.gitignore` excludes secrets and artifacts. `SETUP.md` documents OAuth credential setup from Google Cloud Console.
- [x] **2.1 Implement OAuth 2.0 consent flow** — `authenticate()` in `yt_upload/auth.py` runs `InstalledAppFlow`, saves token to disk, returns credentials. 4 unit tests.
- [x] **2.2 Implement token load and auto-refresh** — `get_credentials()` in `yt_upload/auth.py` loads token from disk, refreshes if expired, falls back to full OAuth flow. 4 unit tests.
- [x] **2.3 Build authenticated YouTube API client** — `build_youtube_client()` in `yt_upload/auth.py` calls `get_credentials()` and returns a `googleapiclient` Resource for YouTube v3. 2 unit tests.
- [x] **2.4 Add `--check` credential health-check command** — `yt-upload --check` builds YouTube client, fetches channel name via `channels.list()`, prints "Channel — Credentials OK" or exits with error. 3 unit tests.
- [x] **3.1 Define and document metadata schema** — Added "Metadata File Format" section to SETUP.md with required/optional fields, defaults, and a complete example.
- [x] **3.2 Implement metadata parser** — `VideoMetadata` dataclass + `parse_metadata()` in `yt_upload/metadata.py`. Uses `python-frontmatter` to extract YAML front-matter, applies config defaults for missing optional fields. 8 unit tests.
- [x] **3.3 Add metadata validation** — `validate_metadata()` in `yt_upload/metadata.py`. Checks title required/≤100 chars, description ≤5000, tags ≤30 each/≤500 total, privacy in allowed set. Returns list of error strings. 8 unit tests.
- [x] **4.1 Implement resumable video upload** — `upload_video()` in `yt_upload/upload.py`. Uses `MediaFileUpload(resumable=True)` with `next_chunk()` loop. Sends snippet + status parts, returns video ID. 5 unit tests.
- [x] **4.2 Add upload progress callback** — `_print_progress()` and `_format_bytes()` in `yt_upload/upload.py`. Prints live progress to stderr with `\r` for in-place updates (e.g. `Uploading: 45% (11.7 MB / 26.1 MB)`). 7 new unit tests.
- [x] **4.3 Handle upload errors with retry** — Retry logic in `upload_video()`: up to 5 retries with exponential backoff (1s–16s) on 403/5xx `HttpError`. Permanent 4xx errors fail immediately. 5 new unit tests.
- [x] **5.1 Implement directory scanner for file pairs** — `scan_directory()` in `yt_upload/batch.py`. Finds `.mp4` files, matches to `.md` by same stem or `_youtube` suffix. Returns sorted pairs, warns on orphans. 7 unit tests.
- [x] **5.2 Implement rate limiter** — `RateLimiter` class in `yt_upload/batch.py`. Enforces configurable minimum interval between calls using `time.monotonic()` and `time.sleep()`. 4 unit tests.
- [x] **5.3 Implement batch upload orchestrator** — `batch_upload()` in `yt_upload/batch.py`. Iterates over file pairs, parses/validates metadata, uploads with rate limiting, returns `BatchResult` with successes and failures. Prints per-video progress and summary to stderr. 5 unit tests.
- [x] **5.4 Add batch progress and summary output** — After batch completes, prints detailed success URLs and failure error details to stderr. Outputs video URLs to stdout (one per line) for machine parsing. 3 unit tests.
- [x] **6.1 Build CLI entry point with `click`** — Full CLI dispatch: single upload (`yt-upload VIDEO METADATA`), batch upload (`--dir`), `--check`, `--privacy` override, `--dry-run`, `--verbose` logging, `--config` path. Validates inputs and metadata before uploading. 12 unit tests (9 new).
- [x] **6.2 Add dry-run mode** — `--dry-run` prints a formatted aligned table with columns File, Title, Privacy, Category, Tags. Long values are truncated. Works for both single and batch modes. 3 new unit tests.
- [x] **6.3 Configure logging** — All stderr output uses Python `logging` module (`logger.error`/`logger.info`) instead of `click.echo(err=True)`. INFO by default, DEBUG with `--verbose`. Format: `[LEVEL] message`. Stdout reserved for machine-parseable output (video URLs). `force=True` in `basicConfig` for reliable reconfiguration. 5 new unit tests.
- [x] **7.1 Unit tests — config loader** — 4 tests in `tests/test_config.py`: valid YAML, partial config with defaults, missing file, empty file. All pass. BDD feature `bdd/021_unit_tests_config_loader.feature`.
- [x] **7.2 Unit tests — metadata parser** — 16 tests in `tests/test_metadata.py`: 8 for `parse_metadata()` (complete front-matter, title-only defaults, config privacy default, missing title, empty front-matter, category as string, YAML list tags, multiline description) + 8 for `validate_metadata()` (valid, empty title, long title, long description, long tag, total tags too long, invalid privacy, multiple errors). All pass. BDD feature `bdd/022_unit_tests_metadata_parser.feature`.
- [x] **7.3 Unit tests — auth module** — 10 tests in `tests/test_auth.py`: 4 for `authenticate()` (returns creds, saves token, uses configured secrets path, requests upload scope) + 4 for `get_credentials()` (loads valid token, refreshes expired, falls back when no token, falls back when refresh fails) + 2 for `build_youtube_client()` (returns resource, propagates auth error). All pass. BDD feature `bdd/023_unit_tests_auth_module.feature`.
- [x] **7.4 Unit tests — upload logic** — 17 tests in `tests/test_upload.py`: 5 for `upload_video()` (returns video ID, correct snippet, correct status, correct part, multi-chunk loop) + 7 for progress (`_format_bytes` MB/KB/B/GB, `_print_progress` to stderr, None no-op, multi-chunk progress output) + 5 for retry (retry on 5xx, retry on 403, fail on 400, max retries exhausted, exponential backoff timing). All pass. BDD feature `bdd/024_unit_tests_upload_logic.feature`.
- [x] **7.5 Unit tests — batch logic** — 19 tests in `tests/test_batch.py`: 7 for `scan_directory()` (matched pairs sorted, exact stem, youtube suffix, exact preferred, orphan mp4/md warns, empty dir) + 4 for `RateLimiter` (first call no sleep, immediate second sleeps full, partial elapsed sleeps remainder, no sleep when elapsed) + 8 for `batch_upload()` (all succeed, mixed success/failure, validation failure skips, parse error skips, empty pairs, summary URLs, summary errors, stdout URLs). All pass. BDD feature `bdd/025_unit_tests_batch_logic.feature`.

## Test Counts
| Type | Count |
|------|-------|
| Unit |  86   |
| BDD  |   0   |
