#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

if [ -z "$1" ]; then
    echo "Usage: bash parse.sh <file.excalidraw>" >&2
    exit 1
fi

EXCALIDRAW="$(realpath "$1")"
EXCALIDRAW_DIR="$(dirname "$EXCALIDRAW")"
STEM="$(basename "${EXCALIDRAW%.excalidraw}")"
RENDERED="$EXCALIDRAW_DIR/rendered"
PARSED="$EXCALIDRAW_DIR/parsed"

mkdir -p "$PARSED" && rm -rf "$PARSED"/*

echo "parse $RENDERED/${STEM}_dark.png..."
uv run --project "$ROOT_DIR/parse-excalidraw" python "$ROOT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "$RENDERED/${STEM}_dark.png" -o "$PARSED"

echo ""
echo "parse $RENDERED/${STEM}_light.png..."
uv run --project "$ROOT_DIR/parse-excalidraw" python "$ROOT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "$RENDERED/${STEM}_light.png" -o "$PARSED"

echo ""
echo "make preview.md..."
(cd "$EXCALIDRAW_DIR" && uv run --project "$ROOT_DIR/parse-excalidraw" python "$ROOT_DIR/parse-excalidraw/make_preview.py")
