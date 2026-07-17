"""
misc svg util functions
"""
import json
import os
import re
import time
import uuid
from xml.etree import ElementTree as ET

from svgpathtools import parse_path  # svgpathtools>=1.6.0


def trim_padding(svg_path, output_path=None, margin=0.5):
    """
    Recompute the SVG viewBox to tightly fit the drawn content.

    :param svg_path: input SVG file path
    :param output_path: output file path; defaults to in-place edit
    :param margin: padding in SVG units beyond tight bounds; default 0.5 matches stroke-width=1 (half on each side)
    """
    tree = ET.parse(svg_path)
    root = tree.getroot()
    svg_ns = "http://www.w3.org/2000/svg"

    xs, ys = [], []
    for elem in root.iter(f"{{{svg_ns}}}path"):
        d = elem.get("d")
        if d:
            xmin, xmax, ymin, ymax = parse_path(d).bbox()
            xs += [xmin, xmax]
            ys += [ymin, ymax]

    if not xs:
        print(f"no paths found in {svg_path}")
        return

    x0 = min(xs) - margin
    y0 = min(ys) - margin
    w = max(xs) - min(xs) + 2 * margin
    h = max(ys) - min(ys) + 2 * margin
    new_vb = f"{x0:.4g} {y0:.4g} {w:.4g} {h:.4g}"

    with open(svg_path) as f:
        content = f.read()
    content = re.sub(r'viewBox="[^"]*"', f'viewBox="{new_vb}"', content)

    out = output_path or svg_path
    with open(out, "w") as f:
        f.write(content)
    print(f"{out}: viewBox={new_vb}")


def _sample_path(path, scale=1.0, samples_per_unit=4):
    """
    Split a svgpathtools Path into subpaths and sample points along each.
    Subpaths are delimited by jumps (M commands) detected as gaps between segment end and next segment start.

    :returns: list of subpaths, each a list of [x, y] pairs in scaled coordinates
    """
    subpaths = []
    current = []
    prev_end = None

    for seg in path:
        # gap between prev end and this start = new subpath
        if prev_end is not None and abs(seg.start - prev_end) > 1e-6:
            if current:
                subpaths.append(current)
            current = []
            prev_end = None

        n = max(2, int(seg.length(error=1e-5) * samples_per_unit))
        start_i = 1 if current else 0  # skip t=0 when continuing to avoid duplicating junction point
        for i in range(start_i, n):
            pt = seg.point(i / (n - 1))
            current.append([pt.real * scale, pt.imag * scale])

        prev_end = seg.end

    if current:
        subpaths.append(current)

    return subpaths


def convert_to_excalidraw(svg_path, output_path=None, scale=20, samples_per_unit=4, stroke_width=2):
    """
    Convert SVG paths to an Excalidraw library item (.excalidrawlib).
    Each subpath becomes a freedraw element; all elements share a groupId so they move together.

    :param svg_path: input SVG file path
    :param output_path: output file path; defaults to same stem with .excalidrawlib extension
    :param scale: multiplier from SVG user units to Excalidraw canvas units
    :param samples_per_unit: sampling density in points per SVG arc-length unit
    :param stroke_width: Excalidraw stroke width in canvas pixels
    """
    tree = ET.parse(svg_path)
    root = tree.getroot()
    svg_ns = "http://www.w3.org/2000/svg"

    group_id = str(uuid.uuid4())
    now_ms = int(time.time() * 1000)
    elements = []

    for elem in root.iter(f"{{{svg_ns}}}path"):
        d = elem.get("d")
        if not d:
            continue
        for points in _sample_path(parse_path(d), scale=scale, samples_per_unit=samples_per_unit):
            xs = [p[0] for p in points]
            ys = [p[1] for p in points]
            x0, y0 = min(xs), min(ys)
            elements.append({
                "id": str(uuid.uuid4()),
                "type": "freedraw",
                "x": x0,
                "y": y0,
                "width": max(xs) - x0,
                "height": max(ys) - y0,
                "angle": 0,
                "strokeColor": "#000000",
                "backgroundColor": "transparent",
                "fillStyle": "hachure",
                "strokeWidth": stroke_width,
                "strokeStyle": "solid",
                "roughness": 0,
                "opacity": 100,
                "groupIds": [group_id],
                "frameId": None,
                "roundness": None,
                "seed": uuid.uuid4().int % (2 ** 31),
                "version": 1,
                "versionNonce": uuid.uuid4().int % (2 ** 31),
                "isDeleted": False,
                "boundElements": None,
                "updated": now_ms,
                "link": None,
                "locked": False,
                "points": [[p[0] - x0, p[1] - y0] for p in points],
                "lastCommittedPoint": None,
                "simulatePressure": False,
                "pressures": [],
            })

    if not elements:
        print(f"no paths found in {svg_path}")
        return

    library = {
        "type": "excalidrawlib",
        "version": 2,
        "source": "https://excalidraw.com",
        "libraryItems": [{
            "status": "unpublished",
            "elements": elements,
            "id": str(uuid.uuid4()),
            "created": now_ms,
        }],
    }

    stem = os.path.splitext(svg_path)[0]
    out = output_path or f"{stem}.excalidrawlib"
    with open(out, "w") as f:
        json.dump(library, f, indent=2)
    print(f"{out}: {len(elements)} element(s)")


if __name__ == "__main__":
    svgs = [f for f in os.listdir("images") if f.endswith(".svg")]
    for path in svgs:
        svg_path = os.path.join("images", path)
        trim_padding(svg_path)
        convert_to_excalidraw(svg_path)
