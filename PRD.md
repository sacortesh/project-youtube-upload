# PRD: YouTube Auto-Upload Script

## Overview
A CLI script that receives an `.mp4` video file and a `.md` metadata file as parameters, connects to a YouTube channel via the YouTube Data API v3, validates credentials/tokens, and uploads the video with title, description, and tags parsed from the markdown file. Supports batch uploads with a one-video-per-minute rate limit.

## Phases & Tasks

### Phase 1: Project Setup & Configuration
1. **Initialize project structure** — Create `pyproject.toml` (or `package.json`) with dependencies, pick language (Python recommended for `google-api-python-client`), set up virtual env config.
2. **Add configuration file support** — Create a config schema (YAML or JSON) for: `client_secrets` path, `token` storage path, target channel ID, default privacy status, rate-limit interval.
3. **Add `.env` / secrets handling** — Document where users place their OAuth `client_secret.json` from Google Cloud Console; add `.gitignore` entries for secrets and token files.

### Phase 2: Authentication & Credential Validation
4. **Implement OAuth 2.0 flow** — Use Google OAuth 2.0 for installed apps: load `client_secret.json`, run consent flow, save refresh/access token to disk.
5. **Implement token refresh logic** — On startup, check if saved token exists and is valid; if expired, use refresh token to obtain a new access token automatically.
6. **Add credential health-check command** — A `--check` CLI flag that validates credentials end-to-end (token load → refresh → test API call to `channels.list`) and reports status without uploading.

### Phase 3: Markdown Metadata Parser
7. **Define markdown metadata schema** — Document the expected `.md` format: YAML front-matter for `title`, `description`, `tags`, `category`, `privacy` (public/private/unlisted).
8. **Implement markdown parser** — Parse the `.md` file, extract YAML front-matter fields, and return a structured metadata object. Fall back to sensible defaults for missing optional fields.
9. **Add metadata validation** — Validate required fields (`title`), enforce YouTube limits (title ≤ 100 chars, description ≤ 5000 chars, max 500 tags, each tag ≤ 30 chars), and return clear error messages.

### Phase 4: Single Video Upload
10. **Implement video upload function** — Use `youtube.videos().insert()` with resumable upload. Pass `snippet` (title, description, tags, categoryId) and `status` (privacyStatus) from parsed metadata.
11. **Add upload progress reporting** — Print upload progress (percentage / bytes sent) to stdout during resumable upload chunks.
12. **Handle upload errors & retries** — Implement exponential backoff for transient errors (5xx, rate-limit 403). Fail clearly on permanent errors (invalid metadata, auth failure, quota exceeded).

### Phase 5: Batch Upload & Rate Limiting
13. **Support batch input (directory mode)** — Accept a directory containing `.mp4`/`.md` file pairs (matched by filename). Enumerate and sort them for sequential upload.
14. **Implement rate limiter** — Enforce a configurable minimum interval (default 60 seconds) between upload starts to stay within YouTube API quotas.
15. **Add batch progress & summary** — Print per-video status (queued → uploading → done/failed) and a final summary (X succeeded, Y failed, with video IDs/URLs for successes).

### Phase 6: CLI Interface & UX
16. **Build CLI entry point** — Use `argparse` (or `click`). Subcommands/flags: `upload <video> <metadata>`, `upload --dir <path>`, `--check`, `--dry-run`, `--privacy`, `--verbose`.
17. **Add dry-run mode** — `--dry-run` parses metadata, validates credentials, and prints what *would* be uploaded without making API calls.
18. **Add logging** — Structured logging (INFO/DEBUG levels) to stderr; keep stdout clean for machine-parseable output (video IDs/URLs).

### Phase 7: Testing
19. **Unit tests — metadata parser** — Test YAML front-matter parsing, defaults, validation errors, edge cases (empty file, missing title, oversized fields).
20. **Unit tests — auth & token refresh** — Mock Google OAuth lib; test token load, refresh, expiry detection, missing credentials error.
21. **Unit tests — upload logic** — Mock YouTube API client; test successful upload, retry on transient error, failure on permanent error.
22. **Integration/BDD tests** — End-to-end scenarios: valid single upload, batch upload, invalid credentials, malformed metadata, dry-run.

### Dependency Order
```
Phase 1 → Phase 2 → Phase 3 (can parallel with 2) → Phase 4 (needs 2+3) → Phase 5 (needs 4) → Phase 6 (needs 4+5) → Phase 7 (all phases)
```

