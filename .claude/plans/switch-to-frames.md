> created 2026-07-17 00:00
> source: ~/.claude/plans/dazzling-strolling-book.md

---
name: dazzling-strolling-book
description: Switch parse-excalidraw from key-color rectangles to Excalidraw frame elements as crop-region markers
metadata:
  type: plan
---

# Switch crop regions from key-color rectangles to Excalidraw frames

## Context

Currently, crop regions are defined by drawing rectangles with a special stroke color (`#9c36b5`, "grape") and binding a same-colored text element to each one. The text becomes the output filename. This requires reserving a color, running a `replace_color()` pass over the full image to erase the metadata, and maintaining a `--color` CLI argument.

Excalidraw `frame` elements are a first-class way to define named regions. They have `x, y, width, height` (same coordinate space), and a `name` field set via the Excalidraw UI. Switching to frames eliminates the key-color convention, the `replace_color` step, the bound-text convention, and all related code.

The key-color path is removed entirely (no fallback).

---

## Critical files

- `render-excalidraw/render.mjs` — Node.js export pipeline
- `parse-excalidraw/parse_excalidraw_pngs.py` — main Python parser
- `.claude/CLAUDE.md` — project docs (key color section needs update)
- `parse-excalidraw/tests/test_parse_excalidraw_pngs.py` — new test file

---

## Steps

### Step 100 — render.mjs: filter frame elements from export

In `render.mjs`, before the `exportToCanvas` call, filter out elements with `type === "frame"`. This prevents frame borders and labels from rendering into the PNG.

```js
const elements = data.elements.filter(el => el.type !== "frame");
const canvas = await exportToCanvas({ elements, appState, files: data.files ?? {} });
```

(Elements inside the frame still render normally — their `frameId` field is irrelevant to the renderer once the frame element itself is absent.)

---

### Step 200 — parse_excalidraw_pngs.py: remove dead code

Remove the following functions entirely (no callers will remain):
- `find_boxes_and_text()`
- `replace_color()`
- `rgb_to_hsv_np()`
- `hex_to_rgb()`
- `get_color_counts()`
- `print_color_counts()`

Update the module docstring to describe the frames-based workflow.

---

### Step 300 — parse_excalidraw_pngs.py: add frame-finding functions

**`resolve_frame_name(frame, elements)`**

Resolves the output file basename for a frame using this priority:
1. `frame["name"]` if non-null and non-empty → sanitize (keep alnum, `.`, `_`, `-`, space)
2. Else: find text elements where `el["frameId"] == frame["id"]`, sort by `(y, x)`, take the first (top-left-most), convert content to `snake_case` (split on whitespace, lowercase, join with `_`), sanitize
3. Else: use `frame["id"]`

**`find_frames(elements)`**

Returns all non-deleted frame elements: `[el for el in elements if el["type"] == "frame" and not el.get("isDeleted")]`.

---

### Step 400 — parse_excalidraw_pngs.py: update `inspect_coordinates`

Change the bounding-box loop from filtering only `rectangle` and `text` to all non-frame, non-deleted elements. This ensures the computed canvas bounds match the PNG export (which also excludes frames):

```python
for el in elements:
    if el["type"] != "frame" and not el.get("isDeleted"):
        ...
```

---

### Step 500 — parse_excalidraw_pngs.py: update `process_box` → `process_frame`

Rename to `process_frame(frame, elements, image, output_dir, theme, canvas_bounds, image_size, i, dry_run)`.

- Replace `text.get("text", f"box_{i}")` with `resolve_frame_name(frame, elements)` 
- Replace `rect["x"], rect["y"], rect["width"], rect["height"]` with frame equivalents
- Remove references to `cleaned_image` (use raw `image` directly — no color removal needed)
- Update docstring

---

### Step 600 — parse_excalidraw_pngs.py: update `process_boxes` → `process_frames`

Rename and rework:
- Replace `find_boxes_and_text(elements, key_color_str)` with `find_frames(elements)`
- Remove `key_color_rgb`, `replace_color()` call, `bg_rgba` / `cleaned_image` lines
- Remove `key_color_str` parameter entirely
- Update print output (remove key-color mentions)
- Pass `image` (not `cleaned_image`) to `process_frame`

---

### Step 700 — parse_excalidraw_pngs.py: update `main()`

- Remove `--color` / `key_color_str` argument and its `process_frames` passthrough
- Update `--help` description

---

### Step 800 — Update `.claude/CLAUDE.md`

Update the "Key color convention" section to describe the frames-based approach. Remove references to `#9c36b5`/grape.

---

### Step 900 — Add unit tests

Create `parse-excalidraw/tests/test_parse_excalidraw_pngs.py`.

Tests to include:
- `test_find_frames_basic` — returns only `type=="frame"` elements, skips `isDeleted`
- `test_find_frames_empty` — handles element list with no frames
- `test_resolve_frame_name_named` — uses `frame["name"]` when set
- `test_resolve_frame_name_from_text` — picks topmost-left text element, converts to snake_case
- `test_resolve_frame_name_fallback` — uses frame id when no name and no text
- `test_transform_coordinates_basic` — spot-check pixel transform math

Run with: `uv run --project parse-excalidraw pytest parse-excalidraw/tests/`

---

## Verification

1. Open `animation-frames.excalidraw` in Excalidraw, name the two frames, re-export via the shell script
2. Run `uv run --project parse-excalidraw python parse-excalidraw/parse_excalidraw_pngs.py <file.excalidraw> <image.png> -o output/ --dry-run` and confirm frames are listed
3. Run without `--dry-run`, confirm cropped PNGs saved with correct basenames
4. Confirm the exported PNG has no frame borders (no thin rectangle lines visible)
5. Run `uv run --project parse-excalidraw pytest parse-excalidraw/tests/ -v`
