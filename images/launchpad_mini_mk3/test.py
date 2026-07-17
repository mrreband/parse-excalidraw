#!/usr/bin/env python3

import json
from pathlib import Path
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


def build_containment_tree(boxes_and_text: list[tuple[dict, dict]]) -> dict:
    """
    Build a parent→children map from a flat list of (rect, text) pairs.

    :returns: dict keyed by rect id (or None for top-level), mapping to list of direct-child (rect, text) pairs.
        "direct" parent = smallest enclosing rect, so grandchildren aren't double-counted
    """
    rects = [r for r, _ in boxes_and_text]

    def contains(outer, inner):
        return (
            outer["id"] != inner["id"]
            and inner["x"] >= outer["x"]
            and inner["y"] >= outer["y"]
            and inner["x"] + inner["width"] <= outer["x"] + outer["width"]
            and inner["y"] + inner["height"] <= outer["y"] + outer["height"]
        )

    parent_id: dict[str, str | None] = {}
    for rect in rects:
        enclosing = [r for r in rects if contains(r, rect)]
        parent_id[rect["id"]] = min(enclosing, key=lambda r: r["width"] * r["height"])["id"] if enclosing else None

    tree: dict[str | None, list] = {None: []}
    for rect, text in boxes_and_text:
        pid = parent_id[rect["id"]]
        tree.setdefault(pid, []).append((rect, text))

    return tree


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

    print(f"Using key_color rgb: {key_color_rgb} (hex #{key_color_str})); bg_rgb: {bg_rgb}, theme: {theme}\n")

    metadata = inspect_coordinates(json_path, image_path)
    canvas_bounds = metadata["canvas_bounds"]
    image_size = metadata["image_size"]
    # print(f"Canvas bounds: {canvas_bounds}\n")
    # print(f"Image size: {image_size}")

    tree = build_containment_tree(boxes_and_text)
    top_level = tree.get(None, [])

    print(f"*** Found {len(boxes_and_text)} box(es) with color {key_color_str} ({len(top_level)} top-level) ***")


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
