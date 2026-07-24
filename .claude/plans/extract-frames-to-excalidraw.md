> created 2026-07-24 00:00
> binary-weaving-pudding.md

---
name: extract-frames-to-excalidraw
description: Add --excalidraw flag to extract each frame as a standalone .excalidraw file
metadata:
  type: plan
  status: pending
---

# Extract frames to .excalidraw

## Context

The parse pipeline currently outputs PNG crops of each frame. A complementary output would be standalone `.excalidraw` files — one per frame — containing only the elements inside that frame, with coordinates shifted to origin. This enables reuse of sub-diagrams in other Excalidraw documents and gives a vector/editable counterpart to the PNG crops. Unlike PNG output, this step is pure JSON manipulation with no dependency on a rendered PNG.

## Files to Modify

- `parse-excalidraw/parse_excalidraw_pngs.py` — reuse `find_frames`, `resolve_frame_name` (import, not duplicate)
- `parse.sh` — add `--excalidraw` flag
- `render_and_parse.sh` — pass `--excalidraw` through to `parse.sh`

## Files to Add

- `parse-excalidraw/extract_frames.py` — standalone script for frame extraction
- tests in `parse-excalidraw/tests/test_extract_frames.py`

## Design

Extract is a separate script (not bolted onto `parse_excalidraw_pngs.py`) because it has no dependency on a rendered PNG — it only needs the `.excalidraw` JSON. This keeps both scripts single-purpose.

Called once per run (not once per theme like the PNG parse). `parse.sh` calls it after the PNG steps when `--excalidraw` is set.

Output files go to the same `parsed/` directory as PNG crops: `parsed/<name>.excalidraw`.

### Coordinate shift

Each element's `x` and `y` are shifted by `(-frame["x"], -frame["y"])` so the output document origin is (0, 0). Elements with `points` arrays (lines, arrows, freedraw) store points as offsets from their own `x/y`, so only the element origin needs shifting — points are unchanged.

### Output JSON structure

```json
{
  "type": "<from source>",
  "version": "<from source>",
  "source": "parse-excalidraw",
  "elements": [...],
  "appState": {"viewBackgroundColor": "<from source appState>"},
  "files": {...}
}
```

`files` is filtered to only include entries referenced by `fileId` on included elements (image elements). `appState` carries only `viewBackgroundColor` from the source; Excalidraw fills in all other defaults on open.

## Steps

### Step 100 — `parse-excalidraw/extract_frames.py`

New script. Accepts `<file.excalidraw> [-o parsed/]`.

- Import `find_frames`, `resolve_frame_name` from `parse_excalidraw_pngs`
- Load JSON; extract `type`, `version`, `elements`, `appState`, `files`
- For each frame:
  - Filter elements: `frameId == frame["id"]` and not `isDeleted`; exclude the frame element itself
  - Shift each element's `x` by `-frame["x"]`, `y` by `-frame["y"]`
  - Collect referenced `fileId` values; filter `files` dict accordingly
  - Write `{"type": type, "version": version, "source": "parse-excalidraw", "elements": [...], "appState": {"viewBackgroundColor": appState.get("viewBackgroundColor", "#ffffff")}, "files": filtered_files}` — carry `type` and `version` from source file
  - Output to `<output_dir>/<name>.excalidraw`

### Step 200 — `parse.sh`: add `--excalidraw` flag

- Parse `--excalidraw` from args
- After the two PNG parse calls, if set: call `extract_frames.py "$EXCALIDRAW" -o "$PARSED"`

### Step 300 — `render_and_parse.sh`: pass `--excalidraw` through

- Parse `--excalidraw` from args; pass to `parse.sh`

### Step 400 — Tests (`test_extract_frames.py`)

- Test coordinate shift: element at (50, 30) in frame at (50, 30) → shifted to (0, 0)
- Test `points` arrays are unchanged after shift
- Test `files` filtering: only referenced fileIds are included
- Test frame element itself is excluded from output
- Test output filename matches `resolve_frame_name`

## Verification

```sh
# with --excalidraw flag
bash render_and_parse.sh --excalidraw images/example/example.excalidraw
# check: parsed/launchpad_mini_mk3.excalidraw exists and is valid JSON
# check: elements have shifted coordinates (x/y relative to frame origin)
# check: no frame element in output elements
# check: parsed/*.png files still present (existing behavior unchanged)

# standalone extract (no render needed)
uv run --project parse-excalidraw python parse-excalidraw/extract_frames.py images/example/example.excalidraw -o /tmp/test-out
```
