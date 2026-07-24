> created 2026-07-23 00:00
> binary-weaving-pudding.md

---
name: output-format-options
description: Add raster format flag (png/jpg/webp) and SVG export support to the render/parse pipeline
metadata:
  type: plan
  status: pending
---

# Output Format Options

## Context

The pipeline currently hardcodes PNG as the output format for both rendered (full canvas) and parsed (cropped frame) outputs. Two improvements were identified:

1. **Raster format flag** — WebP is increasingly preferred for web assets (smaller, lossless, transparent); JPG may be useful for photographic content. Should apply to both rendered and parsed outputs.
2. **SVG export** — `@excalidraw/utils` exposes `exportToSvg`; full-canvas SVG output is resolution-independent and useful for docs/presentations. The rendered files are not just intermediates — they're valid standalone outputs.

Frame-cropping via SVG viewBox is a separate, harder problem deferred to a future plan.

## Files to Modify

- `render-excalidraw/render.mjs`
- `images/render_and_parse.sh`
- `parse-excalidraw/parse_excalidraw_pngs.py`
- `parse-excalidraw/make_preview.py`
- `parse-excalidraw/tests/test_parse_excalidraw_pngs.py`

## Files to Add

- `parse-excalidraw/convert_format.py` — small utility to convert PNG files to a target raster format (used by shell script for rendered outputs)

## Architecture

- `render.mjs` always renders to PNG internally (node-canvas native). WebP support in Cairo is unreliable; converting in Python via PIL is consistent across all formats.
- Raster format conversion for rendered files is done by `convert_format.py` (called from the shell script after each render).
- `parse_excalidraw_pngs.py` saves crops directly in the target format via PIL.
- SVG export is a separate `--svg` flag on `render.mjs` and `render_and_parse.sh`; produces `_dark.svg` and `_light.svg` in `rendered/` alongside the raster outputs.
- `make_preview.py` globs by the active extension so preview.md links to the correct files.

## Steps

### Step 100 — `parse_excalidraw_pngs.py`: add `--format` flag

- Add `--format {png,jpg,webp}` arg (default: `png`)
- Pass format through to `process_frame`; change PIL save call and output filename extension accordingly
- PIL format strings: `"PNG"`, `"JPEG"`, `"WEBP"`; extension map: `png→.png`, `jpg→.jpg`, `webp→.webp`

### Step 200 — Add `parse-excalidraw/convert_format.py`

Simple script: accepts a target format and one or more PNG file paths; converts each in-place (same stem, new extension) using PIL. Used by the shell script to convert rendered PNGs.

```
Usage: uv run python convert_format.py <format> <file.png> [<file.png> ...]
```

### Step 300 — `render_and_parse.sh`: add `--format` flag

- Parse `--format FORMAT` from args (default: `png`)
- After each `render.mjs` call, if format is not `png`, call `convert_format.py` to produce `rendered/${STEM}_dark.<ext>` and `rendered/${STEM}_light.<ext>`
- Pass `--format FORMAT` to both `parse_excalidraw_pngs.py` calls
- Pass `--format FORMAT` (or the extension) to `make_preview.py`

### Step 400 — `render.mjs`: add `--svg` flag

- Parse `--svg` from args
- When set, import `exportToSvg` alongside `exportToCanvas`
- After the raster export, call `exportToSvg` with the same `elements`, `appState`, `files`; serialize with `dom.window.XMLSerializer().serializeToString(svg)`
- Write dark and light SVG variants to `rendered/${STEM}_dark.svg` and `rendered/${STEM}_light.svg`
- Dark SVG: set `exportWithDarkMode: true` in appState before calling `exportToSvg` (SVG supports the filter natively, no manual pixel manipulation needed)

### Step 500 — `render_and_parse.sh`: add `--svg` flag

- Parse `--svg` from args; forward to both `render.mjs` calls

### Step 600 — `make_preview.py`: accept format/extension

- Add `format: str = "png"` param to `generate_preview` and `find_pairs`
- Update glob patterns from `*_dark.png` / `*_light.png` to `*_dark.<ext>` / `*_light.<ext>`
- Update `<img src>` and `<source srcset>` paths to use the correct extension
- Accept `--format` CLI arg (for direct invocation); shell script passes it through

### Step 700 — Tests

- Add tests for `--format jpg` and `--format webp` output in `test_parse_excalidraw_pngs.py`
- Verify output filename extension matches format
- Verify PIL can open the saved file and confirms the correct format

## Verification

```sh
# raster format
cd images/example && bash example.sh --format webp
# check: rendered/example_dark.webp, rendered/example_light.webp
# check: parsed/*_dark.webp, parsed/*_light.webp
# check: preview.md links to .webp files

# svg export
cd images/example && bash example.sh --svg
# check: rendered/example_dark.svg, rendered/example_light.svg exist and are valid XML

# combined
cd images/example && bash example.sh --format webp --svg

# default unchanged
cd images/example && bash example.sh
# check: rendered/*.png, parsed/*.png as before
```
