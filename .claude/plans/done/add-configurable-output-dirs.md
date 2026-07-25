> created 2026-07-24 00:00
> binary-weaving-pudding.md

---
name: configurable-output-dirs-and-subfolders
description: Configurable output dirs and subfolder support via slash-delimited frame names
metadata:
  type: plan
  status: done
---

# Configurable Output Dirs + Subfolder Frame Names

## Context

Currently `RENDERED` and `PARSED` output directories are always derived from the `.excalidraw` file's parent directory. This makes it impossible to render into a `docs/` folder that lives in a different repo or directory tree. Additionally, frame names containing `/` (or `\`) should map to subdirectory paths in the output — e.g., a frame named `"api/overview"` should produce `parsed/api/overview_dark.png`.

## Files to Modify

- `parse-excalidraw/parse_excalidraw_pngs.py` — `_sanitize`, `resolve_frame_name`, `process_frame` (mkdir per file)
- `parse-excalidraw/make_preview.py` — `find_pairs` needs recursive glob to find files in subdirs
- `render.sh` — add `--rendered-dir` flag
- `parse.sh` — add `--rendered-dir` and `--parsed-dir` flags
- `render_and_parse.sh` — parse and pass through both flags
- `parse-excalidraw/tests/test_parse_excalidraw_pngs.py` — update sanitize test, add slash/backslash tests

## Design

### Slash-delimited frame names

`_sanitize` currently strips `/`. The new behavior: normalize `\` → `/` first, then split on `/`, sanitize each path component individually (strip disallowed chars), and rejoin with `/`. The result is a path-like string that `Path(output_dir) / f"{name}{suffix}.png"` naturally resolves to the right nested file.

Since `process_frame` currently calls `output_dir.mkdir(parents=True, exist_ok=True)` at the top of `process_frames` (once for the whole run), subdirectory creation must happen per-file: add `output_file.parent.mkdir(parents=True, exist_ok=True)` before `crop(...).save(output_file)`.

### `make_preview.py` recursive glob

`find_pairs` uses `directory.glob("*_dark.png")` — misses nested files. Change to `directory.rglob("*_dark.png")` and compute the stem as `str(f.relative_to(directory)).removesuffix("_dark.png")`. The `picture_html` paths are then relative paths like `parsed/api/overview` which renders correctly in Markdown.

### Shell flag style

`--rendered-dir=<path>` and `--parsed-dir=<path>` (key=value, parsed with `${arg#--rendered-dir=}`). Both default to the current derived path if not supplied. `render_and_parse.sh` passes them through to both sub-scripts using `${VAR:+--flag="$VAR"}` conditional expansion.

## Steps

### Step 100 — `parse_excalidraw_pngs.py`: slash-preserving sanitize + per-file mkdir

**`_sanitize`** is the character allowlist filter (not snake_case — that's separate logic in the text-element fallback). Currently strips `/`. New behavior: normalize `\` → `/`, split on `/`, apply char-filter to each component, rejoin with `/`:
```python
def _sanitize(name: str) -> str:
    parts = re.split(r"[/\\]", name)
    return "/".join("".join(c for c in p if c.isalnum() or c in "._- ") for p in parts if p)
```
Add `import re` at top.

**`process_frame`**: add per-file mkdir before save:
```python
output_file.parent.mkdir(parents=True, exist_ok=True)
```

### Step 200 — `make_preview.py`: recursive glob

Update `find_pairs`:
```python
def find_pairs(directory: Path) -> list[str]:
    dark = {str(f.relative_to(directory)).removesuffix("_dark.png") for f in directory.rglob("*_dark.png")}
    light = {str(f.relative_to(directory)).removesuffix("_light.png") for f in directory.rglob("*_light.png")}
    return sorted(dark & light)
```

### Step 300 — `render.sh`: add `--rendered-dir` flag

```bash
RENDERED_DIR=""
for arg in "$@"; do
    case "$arg" in
        --frames) FRAMES_FLAG="--frames" ;;
        --rendered-dir=*) RENDERED_DIR="${arg#--rendered-dir=}" ;;
    esac
done
# ...
RENDERED="${RENDERED_DIR:-$EXCALIDRAW_DIR/rendered}"
```
Update usage line to include `[--rendered-dir=<path>]`.

### Step 400 — `parse.sh`: add `--rendered-dir` and `--parsed-dir` flags

```bash
RENDERED_DIR=""
PARSED_DIR=""
for arg in "$@"; do
    case "$arg" in
        --rendered-dir=*) RENDERED_DIR="${arg#--rendered-dir=}" ;;
        --parsed-dir=*)   PARSED_DIR="${arg#--parsed-dir=}" ;;
    esac
done
# ...
RENDERED="${RENDERED_DIR:-$EXCALIDRAW_DIR/rendered}"
PARSED="${PARSED_DIR:-$EXCALIDRAW_DIR/parsed}"
```
Update usage line. The positional arg (excalidraw file) is `${@: -1}` after filtering flags.

### Step 500 — `render_and_parse.sh`: pass both flags through

```bash
RENDERED_DIR=""
PARSED_DIR=""
for arg in "$@"; do
    case "$arg" in
        --frames) FRAMES_FLAG="--frames" ;;
        --rendered-dir=*) RENDERED_DIR="${arg#--rendered-dir=}" ;;
        --parsed-dir=*)   PARSED_DIR="${arg#--parsed-dir=}" ;;
    esac
done
# ...
bash "$SCRIPT_DIR/render.sh" $FRAMES_FLAG ${RENDERED_DIR:+--rendered-dir="$RENDERED_DIR"} "$EXCALIDRAW"
bash "$SCRIPT_DIR/parse.sh" ${RENDERED_DIR:+--rendered-dir="$RENDERED_DIR"} ${PARSED_DIR:+--parsed-dir="$PARSED_DIR"} "$EXCALIDRAW"
```
Update usage line.

### Step 600 — Tests (`test_parse_excalidraw_pngs.py`)

- **Update** `test_resolve_frame_name_sanitizes`: `"foo/bar:baz"` → `"foo/barbaz"` (slash preserved, colon stripped)
- **Add** `test_resolve_frame_name_backslash_normalized`: `name="foo\\bar"` → `"foo/bar"`
- **Add** `test_resolve_frame_name_slash_path`: `name="api/v2/overview"` → `"api/v2/overview"`
- **Add** `test_resolve_frame_name_leading_trailing_slash`: `name="/foo/bar/"` → `"foo/bar"` (empty components dropped)

## Debrief

### Divergences from plan

One meaningful divergence emerged mid-implementation: the plan specified a single updated `_sanitize` that preserves slashes everywhere. During implementation, the user correctly caught that the text-element and frame-ID fallback paths should never produce subdirectories — slashes there would be accidental (e.g. text content like `"input/output"`), not intentional. The fix was to keep `_sanitize` as the flat allowlist filter and introduce `_sanitize_path` (splitting on `/\`, sanitizing each component, rejoining) used exclusively in the explicit `frame["name"]` branch. An additional test (`test_resolve_frame_name_from_text_strips_slash`) was added to codify this constraint.

### What went well

- The plan's flag-passing pattern (`${VAR:+--flag="$VAR"}`) for `render_and_parse.sh` was clean and worked exactly as designed.
- Splitting into `_sanitize` + `_sanitize_path` ended up cleaner than parameterizing a single function.
- The user caught the fallback-name issue before it was committed — a good example of reviewing mid-implementation rather than at the end.

### What could have been caught earlier

The plan should have explicitly noted that slash-path behavior only applies to the `frame["name"]` branch. The distinction between explicit and fallback naming was already in the plan's prose (under Frame convention) but not reflected in the `_sanitize` spec — the spec showed a single function that would have applied globally. A test for the fallback-with-slash case should have been in the original plan.

### Potential for expansion

- `--parsed-dir` could also be accepted by `make_preview.py` directly (currently it only works from cwd). Low priority since `parse.sh` already `cd`s to the excalidraw dir for preview generation.
- Subfolder support could extend to the `extract-frames-to-excalidraw` plan's `.excalidraw` output once that plan is implemented.
- Windows path separators (`\`) are normalized in `_sanitize_path` but untested against real Windows paths — not urgent since the pipeline is Node + Python (both handle `/` on Windows), but worth noting if Windows support becomes a target.

## Verification

```sh
# default behavior unchanged
./render_and_parse.sh images/example/example.excalidraw
# check: parsed/ and rendered/ still relative to images/example/

# custom parsed-dir
./render_and_parse.sh --parsed-dir=/tmp/docs images/example/example.excalidraw
# check: /tmp/docs/<name>_dark.png and _light.png exist

# custom rendered-dir
./render_and_parse.sh --rendered-dir=/tmp/rendered images/example/example.excalidraw
# check: /tmp/rendered/example_dark.png and example_light.png exist

# subfolder frame names — rename a frame in example.excalidraw to "section/subsection",
# then run parse only, check: parsed/section/subsection_dark.png exists

# tests
uv run --project parse-excalidraw pytest parse-excalidraw/tests/
```
