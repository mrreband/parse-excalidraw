#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

RENDERED_DIR=""
PARSED_DIR=""
for arg in "$@"; do
    case "$arg" in
        --rendered-dir=*) RENDERED_DIR="${arg#--rendered-dir=}" ;;
        --parsed-dir=*)   PARSED_DIR="${arg#--parsed-dir=}" ;;
    esac
done

if [ -z "$1" ]; then
    echo "Usage: bash parse.sh [--rendered-dir=<path>] [--parsed-dir=<path>] <file.excalidraw>" >&2
    exit 1
fi

EXCALIDRAW="$(realpath "${@: -1}")"
EXCALIDRAW_DIR="$(dirname "$EXCALIDRAW")"
STEM="$(basename "${EXCALIDRAW%.excalidraw}")"
RENDERED="${RENDERED_DIR:-$EXCALIDRAW_DIR/rendered}"
PARSED="${PARSED_DIR:-$EXCALIDRAW_DIR/parsed}"

mkdir -p "$PARSED" && rm -rf "$PARSED"/*

echo "parse $RENDERED/${STEM}_dark.png..."
uv run --project "$SCRIPT_DIR/parse-excalidraw" python "$SCRIPT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "$RENDERED/${STEM}_dark.png" -o "$PARSED"

echo ""
echo "parse $RENDERED/${STEM}_light.png..."
uv run --project "$SCRIPT_DIR/parse-excalidraw" python "$SCRIPT_DIR/parse-excalidraw/parse_excalidraw_pngs.py" "$EXCALIDRAW" "$RENDERED/${STEM}_light.png" -o "$PARSED"

echo ""
echo "make preview.md..."
(cd "$EXCALIDRAW_DIR" && uv run --project "$SCRIPT_DIR/parse-excalidraw" python "$SCRIPT_DIR/parse-excalidraw/make_preview.py")
