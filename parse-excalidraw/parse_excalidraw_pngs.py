#!/usr/bin/env python3
"""
Extract boxes and associated text from Excalidraw images.

user workflow:
0. define a unique color to use for metadata (e.g., #9c36b5)
1. in excalidraw, draw a rectangle around each region to make an image
2. add and bind text to each rectangle, put it in the top left, not overlapping any content
3. from the hamburger menu, choose "Export Image" and save as PNG
4. save the .excalidraw file
5. run the script: `python extract_boxes.py /path/to/excalidraw/file.excalidraw /path/to/exported-image.png`

script:
1. Parse Excalidraw JSON to find rectangles with color #9c36b5
2. For each rectangle, find the associated text element
3. Load the exported PNG image
4. Detect background color, detect light or dark theme
5. Crop to rectangle bounds
6. Remove text by making that color transparent
7. Save cropped image using the text and theme as filename
"""
import colorsys
import json
from pathlib import Path
import numpy as np  # numpy>=1.24.0
from PIL import Image
import sys


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert hex color string to RGB tuple."""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def load_excalidraw_elements(json_path: Path) -> list[dict]:
    """Load elements from Excalidraw JSON file."""
    with open(json_path) as f:
        data = json.load(f)
    return data.get("elements", [])


def find_boxes_and_text(elements: list[dict], key_color_str: str = "#9c36b5") -> list[tuple[dict, dict]]:
    """
    Find all boxes (rectangles) with the specified text color and their associated text.

    Returns list of (rectangle, text) tuples.
    """
    boxes = []
    text_by_id = {el["id"]: el for el in elements if el["type"] == "text"}

    for el in elements:
        if el["type"] == "rectangle" and el.get("strokeColor", "").lower() == key_color_str.lower():
            # Find associated text via boundElements
            text_el = None
            for bound in el.get("boundElements", []):
                if bound["type"] == "text":
                    text_el = text_by_id.get(bound["id"])
                    break

            if text_el and text_el.get("strokeColor", "").lower() == key_color_str.lower():
                boxes.append((el, text_el))

    return boxes


def inspect_coordinates(json_path: Path, image_path: Path) -> dict:
    """
    Inspect coordinate mapping between Excalidraw and image.

    Returns metadata useful for coordinate transformation.
    """
    elements = load_excalidraw_elements(json_path)
    img = Image.open(image_path)
    image_width, image_height = img.size

    # Find bounding box of all elements
    min_x = float("inf")
    max_x = float("-inf")
    min_y = float("inf")
    max_y = float("-inf")

    for el in elements:
        if el["type"] in ("rectangle", "text"):
            x, y = el.get("x", 0), el.get("y", 0)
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


def get_color_counts(img: Image.Image) -> dict[tuple[int, int, int], int]:
    """Count occurrences of each color in the image."""
    if img.mode != "RGB":
        img = img.convert("RGB")
    arr = np.array(img).reshape(-1, 3)
    colors, counts = np.unique(arr, axis=0, return_counts=True)
    return {tuple(int(c) for c in color): int(count) for color, count in zip(colors, counts)}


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


def print_color_counts(img: Image.Image, exclude_grey: bool = True):
    """Print color counts in the image."""
    counts = get_color_counts(img)
    print("Color counts:")
    for color, count in sorted(counts.items(), key=lambda x: x[1], reverse=True)[:10]:
        if exclude_grey and color[0] == color[1] == color[2]:
            continue
        print(f"  {color}: {count}")


def rgb_to_hsv_np(arr: np.ndarray) -> np.ndarray:
    """
    Vectorized RGB→HSV matching colorsys.rgb_to_hsv

    :param arr: (N, 3) float32 in [0,1].
    :type arr: np.ndarray
    :return: Returns (N, 3)
    :rtype: np.ndarray
    """
    r, g, b = arr[:, 0], arr[:, 1], arr[:, 2]
    maxc = np.maximum(np.maximum(r, g), b)
    minc = np.minimum(np.minimum(r, g), b)
    diff = maxc - minc
    s = np.where(maxc > 0, diff / maxc, 0.0)
    h = np.zeros(len(r), dtype=np.float32)
    nz = diff > 0
    mr, mg, mb = nz & (maxc == r), nz & (maxc == g), nz & (maxc == b)
    h[mr] = ((g[mr] - b[mr]) / diff[mr]) % 6 / 6
    h[mg] = (2.0 + (b[mg] - r[mg]) / diff[mg]) / 6
    h[mb] = (4.0 + (r[mb] - g[mb]) / diff[mb]) / 6
    return np.stack([h, s, maxc], axis=1)


def replace_color(img: Image.Image, old_rgb: tuple, new_rgba: tuple, hue_tolerance: float = 0, min_saturation: float = 0.1) -> Image.Image:
    """
    :param hue_tolerance: max hue angle difference in degrees (0-360) to count as a match;
                          catches anti-aliased edge pixels that share the same hue but differ in saturation/value
    :param min_saturation: minimum HSV saturation required to match;
                           excludes near-grey/white pixels whose hue is undefined and could spuriously match
    """
    target_h, _, _ = colorsys.rgb_to_hsv(old_rgb[0] / 255, old_rgb[1] / 255, old_rgb[2] / 255)
    hue_tolerance_normalized = hue_tolerance / 360
    rgba = img.convert("RGBA")
    arr = np.array(rgba)
    rgb_f = arr[:, :, :3].reshape(-1, 3).astype(np.float32) / 255.0
    hsv = rgb_to_hsv_np(rgb_f)
    h, s = hsv[:, 0], hsv[:, 1]
    hue_diff = np.minimum(np.abs(h - target_h), 1 - np.abs(h - target_h))
    mask = (s >= min_saturation) & (hue_diff <= hue_tolerance_normalized)
    replaced_count = int(mask.sum())
    if replaced_count == 0:
        raise ValueError(f"no pixels replaced with {new_rgba}; check hue_tolerance={hue_tolerance}° and min_saturation={min_saturation}")
    mask_2d = mask.reshape(arr.shape[:2])
    arr[mask_2d] = new_rgba
    return Image.fromarray(arr, "RGBA")


def transform_coordinates(excalidraw_x: float, excalidraw_y: float, excalidraw_w: float, excalidraw_h: float, canvas_bounds: dict, image_size: tuple[int, int]) -> tuple[int, int, int, int]:
    """
    Transform Excalidraw canvas coordinates to image pixel coordinates.

    Returns (x_pixel, y_pixel, width_pixel, height_pixel) in image space.
    Optionally insets by half the stroke width to exclude the border.
    """
    image_width, image_height = image_size
    canvas_width = canvas_bounds["width"]
    canvas_height = canvas_bounds["height"]

    # Scale factors
    scale_x = image_width / canvas_width if canvas_width > 0 else 1
    scale_y = image_height / canvas_height if canvas_height > 0 else 1

    # Transform coordinates (offset by min, then scale)
    x_pixel = int((excalidraw_x - canvas_bounds["min_x"]) * scale_x)
    y_pixel = int((excalidraw_y - canvas_bounds["min_y"]) * scale_y)
    width_pixel = int(excalidraw_w * scale_x) + 50
    height_pixel = int(excalidraw_h * scale_y) + 50

    return x_pixel, y_pixel, width_pixel, height_pixel


def crop(image: Image.Image, x: int, y: int, width: int, height: int) -> Image.Image:
    box = (x, y, x + width, y + height)
    cropped = image.crop(box)
    return cropped


def process_box(rect: dict, text: dict, cleaned_image: Image.Image, output_dir: Path, theme: str | None, canvas_bounds: dict, image_size: tuple[int, int], i: int, dry_run: bool = False):
    """
    Crop and save one box from a pre-cleaned image.

    :param rect: excalidraw rectangle element defining the crop region
    :param text: excalidraw text element bound to the rectangle; its content becomes the output filename
    :param cleaned_image: full image with key-color already removed
    :param theme: "dark" or "light", appended as a suffix to the output filename; omitted if None
    :param canvas_bounds: excalidraw canvas bounding box, used to map canvas coords to pixel coords
    :param i: 1-based index used as fallback filename and log prefix
    """
    text_content = text.get("text", f"box_{i}").strip()
    text_content = "".join(c for c in text_content if c.isalnum() or c in "._- ")

    x, y, w, h = transform_coordinates(rect["x"], rect["y"], rect["width"], rect["height"], canvas_bounds, image_size)

    suffix = f"_{theme}" if theme else ""
    output_file = output_dir / f"{text_content}{suffix}.png"

    # print(f"    - Text: '{text_content}'")
    # print(f"    - Canvas coords: ({rect['x']:.1f}, {rect['y']:.1f}) {rect['width']:.1f}x{rect['height']:.1f}")
    # print(f"    - Image coords: ({x}, {y}) {w}x{h}")
    # # print_color_counts(output_img, exclude_grey=False)

    if dry_run:
        print("    - [DRY RUN - skipping save]\n")
        return

    try:
        crop(cleaned_image, x, y, w, h).save(output_file)
        print(f"    - saved {output_file}")
    except Exception as e:
        print(f"    - Error processing {output_file}: {e}")


def process_boxes(json_path: Path, image_path: Path, output_dir: Path, key_color_str: str = "#9c36b5", dry_run: bool = False):
    """
    :param key_color_str: color that defined boundaries and text (not used in the image for any other purpose)
    :param dry_run: if True, just print what would be done
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    key_color_rgb = hex_to_rgb(key_color_str)

    elements = load_excalidraw_elements(json_path)
    image = Image.open(image_path)
    bg = detect_background(image)
    bg_rgb, theme = bg if bg else (None, None)
    boxes_and_text = find_boxes_and_text(elements, key_color_str)

    print(f"Using key_color rgb: {key_color_rgb} (hex #{key_color_str})); bg_rgb: {bg_rgb}, theme: {theme}")

    metadata = inspect_coordinates(json_path, image_path)
    canvas_bounds = metadata["canvas_bounds"]
    image_size = metadata["image_size"]
    # print(f"Canvas bounds: {canvas_bounds}\n")
    # print(f"Image size: {image_size}")

    print(f"*** Found {len(boxes_and_text)} box(es) with color {key_color_str} ***")

    if not boxes_and_text:
        print("No boxes found.")
        return

    bg_rgba = (*bg_rgb, 255) if bg_rgb else (0, 0, 0, 0)
    cleaned_image = replace_color(image, key_color_rgb, bg_rgba, hue_tolerance=10)

    for i, (rect, text) in enumerate(boxes_and_text, 1):
        process_box(rect, text, cleaned_image, output_dir, theme, canvas_bounds, image_size, i, dry_run)


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json_file", type=Path, help="Excalidraw JSON file")
    parser.add_argument("image_file", type=Path, help="Exported PNG image")
    parser.add_argument("-o", "--output", type=Path, default=Path("output"), help="Output directory (default: output)")
    parser.add_argument( "--color", default="#9c36b5", help="Hex color to treat as metadata (default: #9c36b5)")
    parser.add_argument( "--dry-run", action="store_true", help="Print what would be done without saving")
    args = parser.parse_args()

    if not args.json_file.exists():
        print(f"Error: {args.json_file} not found", file=sys.stderr)
        sys.exit(1)

    if not args.image_file.exists():
        print(f"Error: {args.image_file} not found", file=sys.stderr)
        sys.exit(1)

    process_boxes(args.json_file, args.image_file, args.output, key_color_str=args.color, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
