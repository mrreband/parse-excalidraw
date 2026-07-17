# parse-excalidraw

*render, parse, and crop images from Excalidraw files*

## workflow

1. define a unique color to use for metadata (default ![grape.png](images/example/rendered/grape.png) excalidraw "grape" `#9c36b5`)
2. in excalidraw, draw a rectangle around each region to make an image
3. add and bind text to each rectangle, put it in the top left, not overlapping any content
4. save the `.excalidraw` file to `images/<project>/` (see `images/example/`)
5. run the script: `../render_and_parse.sh /path/to/your.excalidraw`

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

parse `.excalidraw` json + a png (exported by render-excalidraw) to find the key-colored rectangles and crop them to `parsed/`

```sh
cd parse-excalidraw && uv run python parse_excalidraw_pngs.py <file.excalidraw> <image.png> [-o parsed/] [--color #9c36b5]
```

### `parse-excalidraw/make_preview.py`

make a preview.md with <picture> theme-switching HTML for dark/light image pairs in `rendered/` and `parsed/`

```sh
cd parse-excalidraw && uv run python make_preview.py
```

---

## Key color

`#9c36b5` (excalidraw "grape") marks crop-region rectangles and their labels. It must not appear elsewhere in the diagram. To use a different color, set `KEY_COLOR` before running:

```sh
KEY_COLOR="#ff0000" bash ../render_and_parse.sh <file>.excalidraw
```
