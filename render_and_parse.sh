#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# FRAMES_FLAG is a bool to include visible frames in the rendered output
FRAMES_FLAG=""
RENDERED_DIR=""
PARSED_DIR=""
for arg in "$@"; do
    case "$arg" in
        --frames) FRAMES_FLAG="--frames" ;;
        --rendered-dir=*) RENDERED_DIR="${arg#--rendered-dir=}" ;;
        --parsed-dir=*)   PARSED_DIR="${arg#--parsed-dir=}" ;;
    esac
done

if [ -z "$1" ]; then
    echo "Usage: bash render_and_parse.sh [--frames] [--rendered-dir=<path>] [--parsed-dir=<path>] <file.excalidraw>" >&2
    exit 1
fi

EXCALIDRAW="${@: -1}"

bash "$SCRIPT_DIR/render.sh" $FRAMES_FLAG ${RENDERED_DIR:+--rendered-dir="$RENDERED_DIR"} "$EXCALIDRAW"
echo ""
bash "$SCRIPT_DIR/parse.sh" ${RENDERED_DIR:+--rendered-dir="$RENDERED_DIR"} ${PARSED_DIR:+--parsed-dir="$PARSED_DIR"} "$EXCALIDRAW"
