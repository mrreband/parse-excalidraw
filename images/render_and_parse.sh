#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

# FRAMES_FLAG is a bool to include visible frames in the rendered output
FRAMES_FLAG=""
for arg in "$@"; do
    case "$arg" in
        --frames) FRAMES_FLAG="--frames" ;;
    esac
done

if [ -z "$1" ]; then
    echo "Usage: bash render_and_parse.sh [--frames] <file.excalidraw>" >&2
    exit 1
fi

EXCALIDRAW="$(realpath "${@: -1}")"
EXCALIDRAW_DIR="$(dirname "$EXCALIDRAW")"
STEM="$(basename "${EXCALIDRAW%.excalidraw}")"
RENDERED="$EXCALIDRAW_DIR/rendered"
PARSED="$EXCALIDRAW_DIR/parsed"

mkdir -p "$RENDERED" && rm -rf "$RENDERED"/*
mkdir -p "$PARSED" && rm -rf "$PARSED"/*

echo "render $EXCALIDRAW (dark)..."
node "$ROOT_DIR/render-excalidraw/render.mjs" --theme=dark  $FRAMES_FLAG "$EXCALIDRAW" "$RENDERED/${STEM}_dark.png"

echo "render $EXCALIDRAW (light)..."
node "$ROOT_DIR/render-excalidraw/render.mjs" --theme=light $FRAMES_FLAG "$EXCALIDRAW" "$RENDERED/${STEM}_light.png"

echo ""
echo "parse $RENDERED/${STEM}_dark.png..."
uv run --project "$ROOT_DIR/parse-excalidraw" python "$ROOT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "$RENDERED/${STEM}_dark.png" -o "$PARSED"

echo ""
echo "parse $RENDERED/${STEM}_light.png..."
uv run --project "$ROOT_DIR/parse-excalidraw" python "$ROOT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "$RENDERED/${STEM}_light.png" -o "$PARSED"

echo ""
echo "make preview.md..."
(cd "$EXCALIDRAW_DIR" && uv run --project "$ROOT_DIR/parse-excalidraw" python "$ROOT_DIR/parse-excalidraw/make_preview.py")
