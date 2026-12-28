#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
URL="http://127.0.0.1:8080/"
TARGET="${1:-}"
LOG_FILE="${TMPDIR:-/tmp}/film_photo_organizer.log"

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

if command -v python3 >/dev/null 2>&1; then
    PY="python3"
elif command -v python >/dev/null 2>&1; then
    PY="python"
else
    echo "[Film Photo Organizer] Python 3 was not found in PATH."
    echo "Please install Python 3 and try again."
    read -r -p "Press Enter to close..." _
    exit 1
fi

# Auto-install dependencies (Pillow) on first run if missing.
if ! "$PY" -c "import PIL" >/dev/null 2>&1; then
    echo "[Film Photo Organizer] Installing dependencies..."
    "$PY" -m pip install -r "$APP_DIR/requirements.txt" || {
        echo "[Film Photo Organizer] Failed to install dependencies."
        read -r -p "Press Enter to close..." _
        exit 1
    }
fi

# If the server is already running and healthy on port 8080, just open the browser.
if curl -fsS --max-time 1 "${URL}api/config" >/dev/null 2>&1; then
    if [ -n "$TARGET" ]; then
        FPO_URL="$URL" FPO_TARGET="$TARGET" "$PY" -c "import os, urllib.parse, webbrowser; webbrowser.open(os.environ['FPO_URL'] + '?path=' + urllib.parse.quote(os.environ['FPO_TARGET']))"
    else
        open "$URL" >/dev/null 2>&1 || "$PY" -c "import webbrowser; webbrowser.open('$URL')"
    fi
    exit 0
fi

cd "$APP_DIR"
if [ -n "$TARGET" ]; then
    nohup "$PY" -u main.py "$TARGET" >"$LOG_FILE" 2>&1 &
else
    nohup "$PY" -u main.py >"$LOG_FILE" 2>&1 &
fi

# Give main.py a moment to bind and open the browser before this launcher exits.
sleep 1
exit 0
