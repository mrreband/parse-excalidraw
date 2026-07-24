> created 2026-07-24 00:00
> binary-weaving-pudding.md

---
name: split-render-parse-scripts
description: Split render_and_parse.sh into render.sh + parse.sh with render_and_parse.sh as a thin wrapper
metadata:
  type: plan
  status: pending
---

# Split render/parse shell scripts

## Context

`render_and_parse.sh` currently bundles the render and parse steps. The `--frames` flag was added to `render.mjs` to optionally include frame borders in rendered output, but the only way to use it is via `render_and_parse.sh --frames`, which also re-parses and overwrites the clean renders. Running render standalone (e.g. to get a framed reference image) requires an awkward workaround: run with `--frames`, copy outputs, re-run without it.

Splitting into `render.sh` + `parse.sh` makes each step independently invocable while keeping `render_and_parse.sh` as a convenience wrapper that runs both in sequence with unchanged default behavior.

## Files to Add

- `images/render.sh` — standalone render step
- `images/parse.sh` — standalone parse + preview step

## Files to Modify

- `images/render_and_parse.sh` — rewritten as thin wrapper calling render.sh + parse.sh

## Design

Each sub-script is self-contained: it derives its own paths and cleans its own output directory. The wrapper just parses flags and delegates.

`render.sh` cleans `rendered/`; `parse.sh` cleans `parsed/`. When the wrapper calls both in sequence, both cleanings happen naturally — net behavior is identical to today.

## Steps

### Step 100 — `images/render.sh`

New script. Accepts `[--frames] <file.excalidraw>`.

- Parse `--frames` flag; compute `EXCALIDRAW` (realpath), `EXCALIDRAW_DIR` (dirname), `STEM` (basename), `RENDERED` from the provided path
- `mkdir -p "$RENDERED" && rm -rf "$RENDERED"/*`
- Call `render.mjs --theme=dark $FRAMES_FLAG "$EXCALIDRAW" "$RENDERED/${STEM}_dark.png"`
- Call `render.mjs --theme=light $FRAMES_FLAG "$EXCALIDRAW" "$RENDERED/${STEM}_light.png"`

### Step 200 — `images/parse.sh`

New script. Accepts `<file.excalidraw>`.

- Compute `EXCALIDRAW` (realpath), `EXCALIDRAW_DIR` (dirname), `STEM` (basename), `RENDERED`, `PARSED` from the provided path
- `mkdir -p "$PARSED" && rm -rf "$PARSED"/*`
- Call `parse_excalidraw_pngs.py` for dark + light rendered PNGs
- Call `make_preview.py`

### Step 300 — `images/render_and_parse.sh`

Rewrite as thin wrapper:

- Parse `--frames` flag from args; pass through to `render.sh`
- Call `render.sh $FRAMES_FLAG "$EXCALIDRAW"`
- Call `parse.sh "$EXCALIDRAW"`
- Remove the now-redundant path setup and cleanup (those live in sub-scripts)

## Debrief

### Divergence from plan

None. All three steps implemented as specified. One minor addition not in the plan: CLAUDE.md and README.md were updated to document the new scripts and `--frames` flag.

### What went well

The split was clean — the path setup logic duplicates naturally across `render.sh` and `parse.sh` without needing a shared helper, keeping each script self-contained and independently runnable.

### What could be improved

The plan could have explicitly called out documentation updates (CLAUDE.md + README scripts section) as a step rather than catching them at review time.

### Extension notes

- Future format flags (`--format webp`, `--svg`) from the output-formats plan will slot into `render.sh` and `parse.sh` naturally, and `render_and_parse.sh` just passes them through
- `parse.sh` could eventually accept a `--rendered-dir` override to parse from a non-default location

## Verification

```sh
# standalone render (no frames) — renders only, no parse
bash images/render.sh /path/to/file.excalidraw

# standalone render with frames — the key new capability
bash images/render.sh --frames /path/to/file.excalidraw

# standalone parse — parses existing renders without re-rendering
bash images/parse.sh /path/to/file.excalidraw

# full pipeline — default behavior unchanged
bash images/render_and_parse.sh /path/to/file.excalidraw

# full pipeline with frames
bash images/render_and_parse.sh --frames /path/to/file.excalidraw

# per-project scripts unchanged (they call render_and_parse.sh)
cd images/example && bash example.sh
```
