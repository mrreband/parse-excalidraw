# parse-excalidraw

render, parse, and crop images from Excalidraw files

## Workflow

1. define a unique color to use for metadata (e.g., #9c36b5)
2. in excalidraw, draw a rectangle around each region to make an image
3. add and bind text to each rectangle, put it in the top left, not overlapping any content
3. save the `.excalidraw` file to `images/<project>/` (see `images/example/`)
4. make a one-line `images/<project>/<project>.sh` and run it:
   ```sh
   bash ../render_and_parse.sh <file>.excalidraw
   ```

rendered pngs land next to the `.excalidraw` file; cropped outputs land in `images/<project>/parsed/`.

---

## `render-excalidraw/`

export `.excalidraw` to png via nodejs `@excalidraw/utils`

```sh
node render-excalidraw/render.mjs --theme=<dark|light> <file.excalidraw> <out.png>
```

---

## `parse-excalidraw/`

parse `.excalidraw` json + a png (exported by render-excalidraw) to find the key-colored rectangles and crop them to `parsed/`.

```sh
cd parse-excalidraw && uv run python parse_excalidraw_pngs.py <file.excalidraw> <image.png> [-o parsed/] [--color #9c36b5]
```

---

## `images/render_and_parse.sh`

orchestrates both steps: renders dark + light pngs, then parses each. Called from within a project subfolder.

```sh
cd images/<project> && bash ../render_and_parse.sh <file>.excalidraw
```

---

## Key color

`#9c36b5` (purple) marks crop-region rectangles and their labels. It must not appear elsewhere in the diagram. To use a different color, set `KEY_COLOR` before running:

```sh
KEY_COLOR="#ff0000" bash ../render_and_parse.sh <file>.excalidraw
```
