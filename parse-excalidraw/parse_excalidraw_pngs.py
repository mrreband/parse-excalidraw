#!/usr/bin/env python3
"""
parse an excalidraw file

- find frame elements and use their names as output filenames
- crop their regions from an exported png
- save cropped regions as new pngs
"""
import json
import re
from pathlib import Path
import numpy as np  # numpy>=1.24.0
from PIL import Image
import sys

Image.MAX_IMAGE_PIXELS = None  # suppress decompression bomb guard - inputs are trusted local exports


def load_excalidraw_elements(json_path: Path) -> list[dict]:
    """Load elements from Excalidraw JSON file."""
    with open(json_path) as f:
        data = json.load(f)
    return data.get("elements", [])


def _sanitize(name: str) -> str:
    return "".join(c for c in name if c.isalnum() or c in "._- ")


def _sanitize_path(name: str) -> str:
    # split on both slash styles, sanitize each component, rejoin — preserves `/` as a path separator
    parts = re.split(r"[/\\]", name)
    return "/".join(_sanitize(p) for p in parts if p)


def resolve_frame_name(frame: dict, elements: list[dict]) -> str:
    """
    Resolve output file basename for a frame.

    Priority:
    - frame["name"] if non-null/non-empty (sanitized)
    - top-left-most text element with matching frameId, converted to snake_case
    - frame["id"] as last resort
    """
    name = frame.get("name")
    if name:
        return _sanitize_path(name)

    frame_id = frame["id"]
    text_els = [el for el in elements if el.get("type") == "text" and el.get("frameId") == frame_id and not el.get("isDeleted")]
    if text_els:
        text_els.sort(key=lambda el: (el.get("y", 0), el.get("x", 0)))
        raw = text_els[0].get("text", "").strip()
        snake = "_".join(raw.lower().split())
        return _sanitize(snake)

    return frame_id


def find_frames(elements: list[dict]) -> list[dict]:
    """Return all non-deleted frame elements."""
    return [el for el in elements if el["type"] == "frame" and not el.get("isDeleted")]


def inspect_coordinates(json_path: Path, image_path: Path) -> dict:
    """
    Inspect coordinate mapping between Excalidraw and image.

    Returns metadata useful for coordinate transformation.
    """
    elements = load_excalidraw_elements(json_path)
    img = Image.open(image_path)
    image_width, image_height = img.size

    min_x = float("inf")
    max_x = float("-inf")
    min_y = float("inf")
    max_y = float("-inf")

    for el in elements:
        if el.get("isDeleted"):
            continue
        x, y = el.get("x", 0), el.get("y", 0)
        pts = el.get("points")
        if pts:
            # points are relative offsets from (x, y); use them for actual visual bounds
            # (e.g. upward-going lines have points [[0,0],[0,-h]], so y+h would be wrong)
            xs = [x + p[0] for p in pts]
            ys = [y + p[1] for p in pts]
            min_x = min(min_x, min(xs))
            max_x = max(max_x, max(xs))
            min_y = min(min_y, min(ys))
            max_y = max(max_y, max(ys))
        else:
            w, h = el.get("width", 0), el.get("height", 0)
            min_x = min(min_x, x)
            max_x = max(max_x, x + w)
            min_y = min(min_y, y)
            max_y = max(max_y, y + h)

    return {
        "image_size": (image_width, image_height),
        "canvas_bounds": {
            "min_x": min_x,
            "max_x": max_x,
            "min_y": min_y,
            "max_y": max_y,
            "width": max_x - min_x,
            "height": max_y - min_y,
        },
    }


def detect_background(img: Image.Image) -> tuple[tuple[int, int, int], str]:
    """
    Detect background color and theme from corner pixels.
    Returns (rgb, "dark" | "light") if all four corners agree, else None.
    """
    rgb = img.convert("RGB")
    w, h = rgb.size
    corners = [rgb.getpixel((0, 0)), rgb.getpixel((w - 1, 0)), rgb.getpixel((0, h - 1)), rgb.getpixel((w - 1, h - 1))]
    if len(set(corners)) != 1:
        raise ValueError(f"expected all four corners to be the same, but got {set(corners)}")
    bg_rgb = corners[0]
    theme = "dark" if sum(bg_rgb) / 3 < 128 else "light"
    return bg_rgb, theme


EXCALIDRAW_EXPORT_PADDING = 10  # px added on each side by exportToCanvas (DEFAULT_EXPORT_PADDING)


def transform_coordinates(excalidraw_x: float, excalidraw_y: float, excalidraw_w: float, excalidraw_h: float, canvas_bounds: dict, image_size: tuple[int, int]) -> tuple[int, int, int, int]:
    """
    Transform Excalidraw canvas coordinates to image pixel coordinates.

    Returns (x_pixel, y_pixel, width_pixel, height_pixel) in image space.
    Accounts for the 10px padding exportToCanvas adds on each side.
    """
    image_width, image_height = image_size
    canvas_width = canvas_bounds["width"]
    canvas_height = canvas_bounds["height"]

    pad = EXCALIDRAW_EXPORT_PADDING
    # scale from canvas coords to pixels, excluding the padding border
    scale_x = (image_width - 2 * pad) / canvas_width if canvas_width > 0 else 1
    scale_y = (image_height - 2 * pad) / canvas_height if canvas_height > 0 else 1

    x_pixel = int((excalidraw_x - canvas_bounds["min_x"]) * scale_x + pad)
    y_pixel = int((excalidraw_y - canvas_bounds["min_y"]) * scale_y + pad)
    width_pixel = int(excalidraw_w * scale_x)
    height_pixel = int(excalidraw_h * scale_y)

    return x_pixel, y_pixel, width_pixel, height_pixel


def crop(image: Image.Image, x: int, y: int, width: int, height: int) -> Image.Image:
    box = (x, y, x + width, y + height)
    cropped = image.crop(box)
    return cropped


def process_frame(frame: dict, elements: list[dict], image: Image.Image, output_dir: Path, theme: str | None, canvas_bounds: dict, image_size: tuple[int, int], i: int, dry_run: bool = False):
    """
    Crop and save one frame region from the image.

    :param frame: excalidraw frame element defining the crop region
    :param elements: all excalidraw elements (used to resolve frame name from text if needed)
    :param image: full exported image
    :param theme: "dark" or "light", appended as suffix to the output filename; omitted if None
    :param canvas_bounds: excalidraw canvas bounding box, used to map canvas coords to pixel coords
    :param i: 1-based index used as log prefix
    """
    name = resolve_frame_name(frame, elements)
    x, y, w, h = transform_coordinates(frame["x"], frame["y"], frame["width"], frame["height"], canvas_bounds, image_size)

    suffix = f"_{theme}" if theme else ""
    output_file = output_dir / f"{name}{suffix}.png"

    if dry_run:
        print(f"    - [DRY RUN] would save {output_file}\n")
        return

    try:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        crop(image, x, y, w, h).save(output_file)
        print(f"    - saved {output_file}")
    except Exception as e:
        print(f"    - Error processing {output_file}: {e}")


def process_frames(json_path: Path, image_path: Path, output_dir: Path, dry_run: bool = False):
    """
    :param dry_run: if True, just print what would be done
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    elements = load_excalidraw_elements(json_path)
    image = Image.open(image_path)
    bg_rgb, theme = detect_background(image)
    frames = find_frames(elements)

    print(f"bg_rgb: {bg_rgb}, theme: {theme}")

    metadata = inspect_coordinates(json_path, image_path)
    canvas_bounds = metadata["canvas_bounds"]
    image_size = metadata["image_size"]

    print(f"*** Found {len(frames)} frame(s) ***")

    if not frames:
        print("No frames found.")
        return

    for i, frame in enumerate(frames, 1):
        process_frame(frame, elements, image, output_dir, theme, canvas_bounds, image_size, i, dry_run)


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json_file", type=Path, help="Excalidraw JSON file")
    parser.add_argument("image_file", type=Path, help="Exported PNG image")
    parser.add_argument("-o", "--output", type=Path, default=Path("parsed"), help="Output directory (default: parsed)")
    parser.add_argument("--dry-run", action="store_true", help="Print what would be done without saving")
    args = parser.parse_args()

    if not args.json_file.exists():
        print(f"Error: {args.json_file} not found", file=sys.stderr)
        sys.exit(1)

    if not args.image_file.exists():
        print(f"Error: {args.image_file} not found", file=sys.stderr)
        sys.exit(1)

    process_frames(args.json_file, args.image_file, args.output, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
