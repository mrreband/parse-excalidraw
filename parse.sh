#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

EXCALIDRAW_FLAG=""
for arg in "$@"; do
    case "$arg" in
        --excalidraw) EXCALIDRAW_FLAG="--excalidraw" ;;
    esac
done

if [ -z "$1" ]; then
    echo "Usage: bash parse.sh [--excalidraw] <file.excalidraw>" >&2
    exit 1
fi

EXCALIDRAW="$(realpath "${@: -1}")"
EXCALIDRAW_DIR="$(dirname "$EXCALIDRAW")"
STEM="$(basename "${EXCALIDRAW%.excalidraw}")"
RENDERED="$EXCALIDRAW_DIR/rendered"
PARSED="$EXCALIDRAW_DIR/parsed"

mkdir -p "$PARSED" && rm -rf "$PARSED"/*

echo "parse $RENDERED/${STEM}_dark.png..."
uv run --project "$SCRIPT_DIR/parse-excalidraw" python "$SCRIPT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "$RENDERED/${STEM}_dark.png" -o "$PARSED"

echo ""
echo "parse $RENDERED/${STEM}_light.png..."
uv run --project "$SCRIPT_DIR/parse-excalidraw" python "$SCRIPT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "$RENDERED/${STEM}_light.png" -o "$PARSED"

if [ -n "$EXCALIDRAW_FLAG" ]; then
    echo ""
    echo "extract frames to .excalidraw..."
    uv run --project "$SCRIPT_DIR/parse-excalidraw" python "$SCRIPT_DIR/parse-excalidraw/extract_frames.py" "$EXCALIDRAW" -o "$PARSED"
fi

echo ""
echo "make preview.md..."
(cd "$EXCALIDRAW_DIR" && uv run --project "$SCRIPT_DIR/parse-excalidraw" python "$SCRIPT_DIR/parse-excalidraw/make_preview.py")
