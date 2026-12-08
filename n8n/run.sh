#!/usr/bin/env bash
set -euo pipefail

: "${MEET_DRIVE_SOURCE:?Set MEET_DRIVE_SOURCE to the n8n output folder, e.g. drive:Meet議事録}"
root=$(cd -- "$(dirname -- "$0")" && pwd)
docs="$root/.runtime/docs"
mkdir -p "$docs"

pull() {
  rclone sync "$MEET_DRIVE_SOURCE" "$docs" --drive-export-formats txt \
    --include '*.txt' --include '*.md' --include '*.markdown'
}

case "${1:-}" in
  sync) pull ;;
  slack|chat)
    : "${OPENAI_API_KEY:?Set OPENAI_API_KEY}"
    agent="$root/.runtime/intern-aruyo/Hermes Agent型"
    python="$root/.runtime/venv/bin/python"
    if [[ $1 == slack ]]; then
      : "${SLACK_CHANNEL_ID:?Set SLACK_CHANNEL_ID to the authorized channel}"
      : "${SLACK_BOT_TOKEN:?Set SLACK_BOT_TOKEN}"
      : "${SLACK_APP_TOKEN:?Set SLACK_APP_TOKEN}"
    fi
    if [[ $1 == slack ]]; then
      PYTHONPATH="$agent" exec "$python" "$root/slack_sync.py" --docs-dir "$docs" --provider openai --search keyword
    fi
    pull
    exec "$python" "$agent/hermes_agent.py" --docs-dir "$docs" --provider openai --search keyword --chat
    ;;
  *) echo 'Usage: bash run.sh {sync|chat|slack}' >&2; exit 2 ;;
esac
