#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

FRAMES_FLAG=""
for arg in "$@"; do
    case "$arg" in
        --frames) FRAMES_FLAG="--frames" ;;
    esac
done

if [ -z "$1" ]; then
    echo "Usage: bash render.sh [--frames] <file.excalidraw>" >&2
    exit 1
fi

EXCALIDRAW="$(realpath "${@: -1}")"
EXCALIDRAW_DIR="$(dirname "$EXCALIDRAW")"
STEM="$(basename "${EXCALIDRAW%.excalidraw}")"
RENDERED="$EXCALIDRAW_DIR/rendered"

mkdir -p "$RENDERED" && rm -rf "$RENDERED"/*

echo "render $EXCALIDRAW (dark)..."
node "$ROOT_DIR/render-excalidraw/render.mjs" --theme=dark  $FRAMES_FLAG "$EXCALIDRAW" "$RENDERED/${STEM}_dark.png"

echo "render $EXCALIDRAW (light)..."
node "$ROOT_DIR/render-excalidraw/render.mjs" --theme=light $FRAMES_FLAG "$EXCALIDRAW" "$RENDERED/${STEM}_light.png"
