#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# FRAMES_FLAG is a bool to include visible frames in the rendered outpu
FRAMES_FLAG=""
EXCALIDRAW_FLAG=""
for arg in "$@"; do
    case "$arg" in
        --frames)     FRAMES_FLAG="--frames" ;;
        --excalidraw) EXCALIDRAW_FLAG="--excalidraw" ;;
    esac
done

if [ -z "$1" ]; then
    echo "Usage: bash render_and_parse.sh [--frames] [--excalidraw] <file.excalidraw>" >&2
    exit 1
fi

EXCALIDRAW="${@: -1}"

bash "$SCRIPT_DIR/render.sh" $FRAMES_FLAG "$EXCALIDRAW"
echo ""
bash "$SCRIPT_DIR/parse.sh" $EXCALIDRAW_FLAG "$EXCALIDRAW"
