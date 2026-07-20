# parse-excalidraw

*render, parse, and crop images from Excalidraw files*

## workflow

1. in Excalidraw, draw **frames** around each region to crop (Insert → Frame, or `F`)
2. name each frame — the name is used for output file names ([fallback logic below](#fallback-logic-for-unnamed-frames))
3. save the `.excalidraw` file to `images/<project>/` (see `images/example/example.excalidraw`)
4. run the script: `../render_and_parse.sh /path/to/your.excalidraw`

> note: frames can be nested - one image per frame, the objects to render are based on coordinates, no hierarchy

## output

[example diagram with output](images/example/README.md)

- *rendered pngs land in `images/<project>/rendered`*
- *cropped pngs land in `images/<project>/parsed/`*
- *preview.md lands next to the input file `images/<project>/preview.md`*

---

## scripts

### `images/render_and_parse.sh`

run all three scripts in sequence:
1. [render dark + light pngs](#render-excalidrawrendermjs)
2. [parse each png](#parse-excalidrawparse_excalidraw_pngspy)
3. [make preview.md](#parse-excalidrawmake_previewpy)

```sh
cd images/<project> && bash ../render_and_parse.sh <file>.excalidraw
```

---

### `render-excalidraw/render.mjs`

export `.excalidraw` to png via nodejs `@excalidraw/utils`

```sh
node render-excalidraw/render.mjs --theme=<dark|light> <file.excalidraw> <out.png>
```

### `parse-excalidraw/parse_excalidraw_pngs.py`

parse `.excalidraw` json + a png (exported by render-excalidraw) to find frame elements and crop them to `parsed/`

```sh
cd parse-excalidraw && uv run python parse_excalidraw_pngs.py <file.excalidraw> <image.png> [-o parsed/] [--dry-run]
```

### `parse-excalidraw/make_preview.py`

make a preview.md with `<picture>` theme-switching HTML for dark/light image pairs in `rendered/` and `parsed/`

```sh
cd parse-excalidraw && uv run python make_preview.py
```


---

## fallback logic for unnamed frames

> For frames with no name, use the following for output file name:
>    1. use the top-left-most text element in the frame (if any), (convert to snake_case)
>    2. fallback on frame ID as a last resort

