#!/usr/bin/env python3
"""Rebuild ACME's code-drawn native transfusion panel textures (square, flat).

Requires Pillow and HEMTT. These are UI primitives, not replacement medical art.
Run: python tools/generate_transfusion_chrome.py --hemtt /path/to/hemtt
All native output is power-of-two PAA; temporary PNGs are never shipped.

Every surface is a square-cornered nine-slice. Flat fills follow ACM's own
medical menu; only the window, popups and selected states carry a hairline.
The dropdown is recessed: it sits under its card, whose shadow falls on its top.
Selection is marked by an accent bar (left edge for cards and buttons, bottom
edge for tabs) instead of a glowing outline.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image, ImageColor, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "addons/acm_extended/ui/transfusion"
SIZE = 64
# The corner slice renders about 7 px at 1080p, so 9/64 is about a 1 px hairline
# and 18/64 about a 2 px accent bar.
BORDER = 9
ACCENT = 18
PARTS = ("tl", "top", "tr", "left", "center", "right", "bl", "bottom", "br")
# profile: (fill, hairline or None, accent colour or None, accent edge)
PROFILES = {
    "window": ("#0f1012", "#2a2c31", None, None),
    "panel": ("#16171a", None, None, None),
    "button": ("#222428", None, None, None),
    "selected": ("#2c2e33", "#4a4d55", "#c9ccd2", "left"),
    "tab": ("#1c1c1c", None, None, None),
    "tab_selected": ("#292929", None, "#cccccc", "bottom"),
    "popup": ("#1a1b1f", "#3b3e45", None, None),
    "piggyback": ("#1d1b21", None, "#7d7490", "left"),
    "piggyback_selected": ("#2a2730", "#4f4a5c", "#b3a9c7", "left"),
    "dropdown": ("#131417", None, None, None),
}
# A recessed profile lies under the surface above it: it has no top hairline, and that surface's
# shadow (this colour, fading out over the top slice) falls on its top edge instead.
RECESSED = {"dropdown": "#000000"}

EDGES = {
    "tl": ("top", "left"), "top": ("top",), "tr": ("top", "right"),
    "left": ("left",), "center": (), "right": ("right",),
    "bl": ("bottom", "left"), "bottom": ("bottom",), "br": ("bottom", "right"),
}


def band(edge: str, width: int) -> tuple[int, int, int, int]:
    last = SIZE - 1
    return {
        "top": (0, 0, last, width - 1),
        "bottom": (0, SIZE - width, last, last),
        "left": (0, 0, width - 1, last),
        "right": (SIZE - width, 0, last, last),
    }[edge]


def render_parts(fill: str, stroke: str | None, accent: str | None, accent_edge: str | None,
                 shadow: str | None = None) -> dict[str, Image.Image]:
    """Square slices: hairline on the outer edges, accent bar drawn last on its edge."""
    parts = {}
    for part, edges in EDGES.items():
        image = Image.new("RGBA", (SIZE, SIZE), fill)
        draw = ImageDraw.Draw(image)
        if shadow and "top" in edges:
            base, dark = ImageColor.getrgb(fill), ImageColor.getrgb(shadow)
            for row in range(SIZE):
                weight = 0.7 * (1 - row / SIZE) ** 2
                draw.line((0, row, SIZE - 1, row),
                          fill=tuple(round(b + (d - b) * weight) for b, d in zip(base, dark)))
        if stroke:
            for edge in edges:
                if shadow and edge == "top":
                    continue
                draw.rectangle(band(edge, BORDER), fill=stroke)
        if accent and accent_edge in edges:
            draw.rectangle(band(accent_edge, ACCENT), fill=accent)
        parts[part] = image
    return parts


ICON_SIZE = 32
ICON_SCALE = 8
ICON_INK = (255, 255, 255, 255)


def render_icons() -> dict[str, Image.Image]:
    """White card-control glyphs on transparency; the control's text colour tints them."""
    def canvas():
        image = Image.new("RGBA", (ICON_SIZE * ICON_SCALE,) * 2, (255, 255, 255, 0))
        return image, ImageDraw.Draw(image)

    def px(*points):
        return [(x * ICON_SCALE, y * ICON_SCALE) for x, y in points]

    icons = {}
    image, draw = canvas()
    draw.polygon(px((11.5, 9), (11.5, 23), (23, 16)), fill=ICON_INK)
    icons["play"] = image
    image, draw = canvas()
    draw.rectangle(px((10, 9), (14, 23)), fill=ICON_INK)
    draw.rectangle(px((18, 9), (22, 23)), fill=ICON_INK)
    icons["pause"] = image
    image, draw = canvas()
    draw.line(px((10, 13), (16, 19), (22, 13)), fill=ICON_INK, width=2 * ICON_SCALE, joint="curve")
    icons["more"] = image
    image, draw = canvas()
    draw.line(px((10, 19), (16, 13), (22, 19)), fill=ICON_INK, width=2 * ICON_SCALE, joint="curve")
    icons["less"] = image
    return {key: value.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS) for key, value in icons.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hemtt", default=shutil.which("hemtt"), help="HEMTT executable")
    parser.add_argument("--png-output", type=Path, help="Optional PNG inspection directory")
    args = parser.parse_args()
    if not args.hemtt:
        parser.error("HEMTT is required; supply --hemtt")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if args.png_output:
        args.png_output.mkdir(parents=True, exist_ok=True)
    assets = []
    with tempfile.TemporaryDirectory(prefix="acme-transfusion-chrome-") as temporary:
        for profile, spec in PROFILES.items():
            parts = render_parts(*spec, shadow=RECESSED.get(profile))
            for part in PARTS:
                name = f"{profile}_{part}_ca"
                png = Path(temporary) / f"{name}.png"
                paa = OUTPUT / f"{name}.paa"
                parts[part].save(png)
                if args.png_output:
                    parts[part].save(args.png_output / png.name)
                subprocess.run([args.hemtt, "utils", "paa", "convert", "--no-color", str(png), str(Path(temporary) / paa.name)],
                               check=True, capture_output=True, text=True)
                shutil.move(str(Path(temporary) / paa.name), str(paa))
                assets.append({"file": paa.name, "profile": profile, "part": part,
                               "sha256": hashlib.sha256(paa.read_bytes()).hexdigest()})
        for key, image in render_icons().items():
            name = f"icon_{key}_ca"
            png = Path(temporary) / f"{name}.png"
            paa = OUTPUT / f"{name}.paa"
            image.save(png)
            if args.png_output:
                image.save(args.png_output / png.name)
            subprocess.run([args.hemtt, "utils", "paa", "convert", str(png), str(Path(temporary) / paa.name)],
                           check=True, capture_output=True, text=True)
            shutil.move(str(Path(temporary) / paa.name), str(paa))
            assets.append({"file": paa.name, "profile": "icon", "part": key,
                           "sha256": hashlib.sha256(paa.read_bytes()).hexdigest()})
    manifest = {
        "schema": 2,
        "generator": "tools/generate_transfusion_chrome.py",
        "size": [SIZE, SIZE],
        "corners": "square",
        "sourceBorderWidth": BORDER,
        "sourceAccentWidth": ACCENT,
        "parts": PARTS,
        "profiles": {key: {"fill": fill, "border": stroke, "accent": accent, "accentEdge": edge}
                     for key, (fill, stroke, accent, edge) in PROFILES.items()},
        "recessed": RECESSED,
        "icons": {"size": [ICON_SIZE, ICON_SIZE], "glyphs": ["play", "pause", "more", "less"]},
        "assets": assets,
    }
    (OUTPUT / "chrome_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(assets)} native square UI textures and icons in {OUTPUT}")


if __name__ == "__main__":
    main()
