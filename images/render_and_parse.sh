#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

if [ -z "$1" ]; then
    echo "Usage: bash render_and_parse.sh <file.excalidraw>" >&2
    exit 1
fi

EXCALIDRAW="$1"
STEM="${EXCALIDRAW%.excalidraw}"
KEY_COLOR="${KEY_COLOR:-#9c36b5}"

mkdir -p rendered

echo "render $EXCALIDRAW (dark)..."
node "$ROOT_DIR/render-excalidraw/render.mjs" --theme=dark  "$EXCALIDRAW" "rendered/${STEM}_dark.png"

echo "render $EXCALIDRAW (light)..."
node "$ROOT_DIR/render-excalidraw/render.mjs" --theme=light "$EXCALIDRAW" "rendered/${STEM}_light.png"

echo ""
echo "parse rendered/${STEM}_dark.png..."
uv run --project "$ROOT_DIR/parse-excalidraw" python "$ROOT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "rendered/${STEM}_dark.png"  --color "$KEY_COLOR" -o parsed

echo ""
echo "parse rendered/${STEM}_light.png..."
uv run --project "$ROOT_DIR/parse-excalidraw" python "$ROOT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "rendered/${STEM}_light.png" --color "$KEY_COLOR" -o parsed

echo ""
echo "make preview.md..."
uv run --project "$ROOT_DIR/parse-excalidraw" python "$ROOT_DIR/parse-excalidraw/make_preview.py"
