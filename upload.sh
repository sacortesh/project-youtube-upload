#!/usr/bin/env bash
# upload.sh — Simple wrapper for yt-upload
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# ── Helpers ──────────────────────────────────────────────────────────────────

usage() {
  cat <<EOF
Usage: ./upload.sh <command> [options]

Commands:
  single <video.mp4> <metadata.md>   Upload one video
  batch  <directory>                 Upload all paired .mp4/.md files in a dir
  check                              Verify YouTube credentials
  select-channel                     Select which channel to upload to
  dry-run <video.mp4> <metadata.md>  Preview upload without executing it

Options (append to any command):
  --privacy public|private|unlisted  Override privacy (default: private)
  --limit N                          Max videos to upload in this run
  --verbose                          Enable debug logging

Examples:
  ./upload.sh single video.mp4 video.md
  ./upload.sh single video.mp4 video.md --privacy public
  ./upload.sh batch ./videos/
  ./upload.sh batch ./videos/ --privacy unlisted
  ./upload.sh dry-run video.mp4 video.md
  ./upload.sh check
EOF
}

die() { echo "ERROR: $*" >&2; exit 1; }

# ── Setup checks ─────────────────────────────────────────────────────────────

command -v uv >/dev/null 2>&1 || die "uv is not installed. Install it from https://docs.astral.sh/uv/"

[[ -f "client_secret.json" ]] || die "client_secret.json not found. Download it from Google Cloud Console (OAuth 2.0 Desktop App credentials)."

# Sync dependencies if venv not ready
[[ -f ".venv/bin/yt-upload" ]] || {
  echo "Installing dependencies..."
  uv sync
}

RUN="uv run yt-upload"

# ── Dispatch ─────────────────────────────────────────────────────────────────

[[ $# -gt 0 ]] || { usage; exit 0; }

CMD="$1"; shift

case "$CMD" in
  single)
    [[ $# -ge 2 ]] || die "Usage: ./upload.sh single <video.mp4> <metadata.md>"
    VIDEO="$1"; METADATA="$2"; shift 2
    $RUN "$VIDEO" "$METADATA" "$@"
    ;;
  batch)
    [[ $# -ge 1 ]] || die "Usage: ./upload.sh batch <directory>"
    DIR="$1"; shift
    $RUN --dir "$DIR" "$@"
    ;;
  check)
    $RUN --check "$@"
    ;;
  select-channel)
    $RUN --select-channel "$@"
    ;;
  dry-run)
    [[ $# -ge 2 ]] || die "Usage: ./upload.sh dry-run <video.mp4> <metadata.md>"
    VIDEO="$1"; METADATA="$2"; shift 2
    $RUN --dry-run "$VIDEO" "$METADATA" "$@"
    ;;
  help|--help|-h)
    usage
    ;;
  *)
    die "Unknown command: $CMD. Run ./upload.sh help for usage."
    ;;
esac
