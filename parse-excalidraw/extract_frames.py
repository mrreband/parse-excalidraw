#!/usr/bin/env python3
"""
extract each frame from an excalidraw file as a standalone .excalidraw file

- one output file per frame, containing only elements inside that frame
- coordinates shifted so frame origin becomes (0, 0)
"""
import json
import sys
from pathlib import Path

from parse_excalidraw_pngs import find_frames, resolve_frame_name


def load_excalidraw(json_path: Path) -> dict:
    with open(json_path) as f:
        return json.load(f)


def extract_frame(frame: dict, elements: list[dict], files: dict) -> dict:
    """
    :param frame: frame element defining the region to extract
    :param elements: all elements from the source file
    :param files: files dict from the source file (embedded images)
    :returns: elements/files scoped to the frame, with coordinates shifted to origin
    """
    frame_id = frame["id"]
    ox, oy = frame["x"], frame["y"]

    included = [
        el for el in elements
        if el.get("frameId") == frame_id and not el.get("isDeleted") and el["type"] != "frame"
    ]

    shifted = []
    for el in included:
        el = dict(el)
        el["x"] = el.get("x", 0) - ox
        el["y"] = el.get("y", 0) - oy
        shifted.append(el)

    referenced_file_ids = {el["fileId"] for el in shifted if "fileId" in el}
    filtered_files = {k: v for k, v in files.items() if k in referenced_file_ids}

    return shifted, filtered_files


def process_frames(json_path: Path, output_dir: Path, dry_run: bool = False):
    """
    :param dry_run: if True, just print what would be done
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    data = load_excalidraw(json_path)
    elements = data.get("elements", [])
    appstate = data.get("appState", {})
    files = data.get("files", {})
    frames = find_frames(elements)

    print(f"*** Found {len(frames)} frame(s) ***")

    for frame in frames:
        name = resolve_frame_name(frame, elements)
        output_path = output_dir / f"{name}.excalidraw"

        if dry_run:
            print(f"    - [DRY RUN] would save {output_path}")
            continue

        shifted_elements, filtered_files = extract_frame(frame, elements, files)
        output = {
            "type": data.get("type", "excalidraw"),
            "version": data.get("version", 2),
            "source": "parse-excalidraw",
            "elements": shifted_elements,
            "appState": {"viewBackgroundColor": appstate.get("viewBackgroundColor", "#ffffff")},
            "files": filtered_files,
        }
        output_path.write_text(json.dumps(output, indent=2))
        print(f"    - saved {output_path}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json_file", type=Path, help="Excalidraw JSON file")
    parser.add_argument("-o", "--output", type=Path, default=Path("parsed"), help="Output directory (default: parsed)")
    parser.add_argument("--dry-run", action="store_true", help="Print what would be done without saving")
    args = parser.parse_args()

    if not args.json_file.exists():
        print(f"Error: {args.json_file} not found", file=sys.stderr)
        sys.exit(1)

    process_frames(args.json_file, args.output, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
