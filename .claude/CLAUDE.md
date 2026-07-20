# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Two-component pipeline for extracting and cropping sub-images from Excalidraw diagrams:

1. **`render-excalidraw/`** — Node.js: exports `.excalidraw` → PNG (dark or light theme)
2. **`images/`** — Python + per-project folders: parses `.excalidraw` JSON + the exported PNG to crop named sub-regions and save them to `output/`

Each project under `images/` (e.g., `launchpad_mini_mk3/`, `quadbox/`) has a `.sh` script that orchestrates both steps end-to-end.

## Commands

### Node (render-excalidraw)

```sh
# from render-excalidraw/
npm run render -- [--theme=dark|light] <file.excalidraw> <output.png>
# or directly:
node render.mjs --theme=dark foo.excalidraw foo_dark.png
```

### Python (parse)

```sh
# from an images/ subfolder (or anywhere)
uv run --project /path/to/parse-excalidraw python parse-excalidraw/parse_excalidraw_pngs.py <file.excalidraw> <image.png> [-o output/] [--dry-run]

# from repo root (transform_svg.py scans images/ relative to cwd)
uv run --project parse-excalidraw python parse-excalidraw/transform_svg.py
```

### Per-project shell scripts

Each image subfolder contains a `.sh` that renders PNGs then parses them:

```sh
cd images/launchpad_mini_mk3 && bash launchpad_mini_mk3_full.sh
```

## Architecture

### render-excalidraw/render.mjs

Polyfills browser globals (via `jsdom` + `canvas`) so `@excalidraw/utils` can run in Node. Key detail: Cairo (node-canvas) doesn't implement the CSS `invert(93%) hue-rotate(180deg)` filter Excalidraw uses for dark mode, so `applyDarkModeFilter()` replicates it manually on raw pixel data.

### images/parse_excalidraw_pngs.py

Main parsing script. Workflow:

1. Load `.excalidraw` JSON; find all `frame` elements (non-deleted)
2. For each frame, resolve its output filename: use `frame.name` if set, else the top-left-most text element inside the frame converted to snake_case, else the frame ID
3. Detect background color + theme (dark/light) from corner pixels of the exported PNG
4. Compute canvas→pixel coordinate transform from the non-frame element bounding box vs image size
5. Crop each frame region and save as `<name>_<theme>.png`

Frame borders are excluded from the exported PNG by filtering them out in `render.mjs` before calling `exportToCanvas`.

### images/transform_svg.py

Converts SVG `<path>` elements into Excalidraw `freedraw` elements and writes `.excalidrawlib` files. Uses `svgpathtools` to sample arc-length-uniform points along each subpath. All subpaths from one SVG share a `groupId` so they move as a unit in Excalidraw.

## Frame convention

Crop regions are defined using Excalidraw **frame** elements. Name each frame in the Excalidraw UI to set the output filename. If a frame has no name, the top-left-most text element inside it is used (converted to snake_case); if there are none, the frame ID is used as a fallback.

