#!/usr/bin/env python3
"""
make a preview.md with <picture> theme-switching HTML
for dark/light image pairs in `rendered/` and `parsed/`
"""
from pathlib import Path


def find_pairs(directory: Path) -> list[str]:
    """find matching "_dark.png" and "_light.png" stems in the provided directory (recursive)"""
    dark = {str(f.relative_to(directory)).removesuffix("_dark.png") for f in directory.rglob("*_dark.png")}
    light = {str(f.relative_to(directory)).removesuffix("_light.png") for f in directory.rglob("*_light.png")}
    return sorted(dark & light)


def picture_html(stem: str, subdir: str) -> str:
    dark = f"{subdir}/{stem}_dark.png"
    light = f"{subdir}/{stem}_light.png"
    return (
        f'<picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="{dark}">'
        f'<source media="(prefers-color-scheme: light)" srcset="{light}">'
        f'<img alt="{stem}" src="{light}">'
        f'</picture>'
    )


def generate_preview(output_path: Path = Path("preview.md")):
    project_name = Path.cwd().name
    sections = []

    for subdir in ("rendered", "parsed"):
        d = Path(subdir)
        if not d.exists():
            continue
        pairs = find_pairs(d)
        if not pairs:
            continue
        lines = [f"## {subdir}\n"]
        for stem in pairs:
            lines.append(picture_html(stem, subdir))
            lines.append("")
        sections.append("\n".join(lines))

    output_path.write_text(f"# {project_name}\n\n" + "\n---\n\n".join(sections) + "\n")
    print(f"    - saved {output_path}")


if __name__ == "__main__":
    generate_preview()
