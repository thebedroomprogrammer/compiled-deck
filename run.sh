#!/usr/bin/env bash
# Runs Compiled '26 on your Stream Deck XL.
# Pauses the Elgato Stream Deck app while it runs and reopens it when you stop (Ctrl+C).
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# hidapi from Homebrew, and the virtualenv from stream-deck-agent (has streamdeck + Pillow).
export DYLD_LIBRARY_PATH="/opt/homebrew/lib:/usr/local/lib:${DYLD_LIBRARY_PATH:-}"
PY="$HOME/Projects/stream-deck-agent/.venv/bin/python"
[[ -x "$PY" ]] || PY="$(command -v python3)"

needs_deck=1
for a in "$@"; do
  [[ $a == --preview || $a == -h || $a == --help ]] && needs_deck=0
done

reopen=0
if [[ $needs_deck == 1 ]] && pgrep -xq "Stream Deck"; then
  echo "Pausing the Elgato Stream Deck app while Compiled runs..."
  osascript -e 'quit app "Elgato Stream Deck"' >/dev/null 2>&1 || true
  # It can take a few seconds to exit, and sometimes refuses a polite quit.
  for _ in 1 2 3 4 5 6 7 8; do pgrep -xq "Stream Deck" || break; sleep 1; done
  if pgrep -xq "Stream Deck"; then pkill -x "Stream Deck" || true; sleep 1; fi
  reopen=1
fi
cleanup() {
  if [[ $reopen == 1 ]]; then
    open -a "Elgato Stream Deck" && echo "Reopened the Elgato Stream Deck app." || true
  fi
}
trap cleanup EXIT

"$PY" "$DIR/compiled_deck.py" "$@"
