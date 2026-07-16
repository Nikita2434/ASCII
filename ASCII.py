#!/usr/bin/env python3
"""
ascii_svg.py - Convert an image into an animated, self-typing ASCII SVG.

Usage:
    python3 ascii_svg.py                    # auto-detect newest image in ~/Downloads/ascii
    python3 ascii_svg.py path/to/image.png  # explicit override

Dependencies: Pillow only.
"""

import os
import sys
import glob
from PIL import Image

# ---------------- config ----------------
ASCII_DIR = os.path.dirname(os.path.abspath(__file__))

CHARS = " .:-=+*#%@"        # index 0 = brightest -> blank, last = darkest
COLS = 100                  # target character columns
CHAR_ASPECT = 0.5           # squashes rows to compensate for tall monospace glyphs

CHAR_W = 8                  # px per column in the output grid
CHAR_H = 16                 # px per row (2:1 matches most monospace fonts)
FONT_SIZE = 15
FONT_FAMILY = "Consolas, 'Cascadia Mono', 'DejaVu Sans Mono', 'Courier New', monospace"

BG_COLOR = "#0d1117"
FG_COLOR = "#c9d1d9"
CURSOR_COLOR = "#58a6ff"

CHAR_DUR = 0.002            # seconds revealed per character (typing speed)

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"}
# -----------------------------------------


def find_image():
    """Explicit path if given, otherwise newest image dropped in ASCII_DIR."""
    if len(sys.argv) > 1:
        path = sys.argv[1]
        if not os.path.isfile(path):
            sys.exit(f"error: '{path}' not found")
        return path

    os.makedirs(ASCII_DIR, exist_ok=True)
    candidates = [
        f for f in glob.glob(os.path.join(ASCII_DIR, "*"))
        if os.path.splitext(f)[1].lower() in IMAGE_EXTS
    ]
    if not candidates:
        sys.exit(f"no image found in {ASCII_DIR} - drop one in and re-run")
    candidates.sort(key=os.path.getmtime, reverse=True)
    return candidates[0]


def image_to_grid(path):
    """Grayscale -> downsampled -> character grid. Bright pixels become spaces."""
    img = Image.open(path).convert("L")
    w, h = img.size
    rows = max(1, round(h * (COLS / w) * CHAR_ASPECT))
    img = img.resize((COLS, rows), Image.LANCZOS)
    pixels = list(img.getdata())

    ramp_max = len(CHARS) - 1
    grid = []
    for r in range(rows):
        row_chars = []
        for c in range(COLS):
            brightness = pixels[r * COLS + c]                 # 0 (dark) .. 255 (bright)
            idx = round((255 - brightness) / 255 * ramp_max)  # bright -> 0 -> ' '
            row_chars.append(CHARS[idx])
        grid.append("".join(row_chars))
    return grid


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_svg(grid):
    rows = len(grid)
    cols = COLS
    row_w_px = cols * CHAR_W
    svg_w = row_w_px
    svg_h = rows * CHAR_H
    row_dur = cols * CHAR_DUR

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {svg_w} {svg_h}" width="{svg_w}" height="{svg_h}">',
        f'<rect x="0" y="0" width="{svg_w}" height="{svg_h}" fill="{BG_COLOR}"/>',
        f'<style>text{{font-family:{FONT_FAMILY};font-size:{FONT_SIZE}px;'
        f'fill:{FG_COLOR};white-space:pre;}}</style>',
    ]

    defs = ["<defs>"]
    body = []

    for i, row in enumerate(grid):
        row_y = i * CHAR_H
        baseline = row_y + CHAR_H * 0.8
        begin = i * row_dur
        clip_id = f"clip{i}"

        # Row reveal: a clip rect that grows left -> right, then freezes full width.
        defs.append(f'<clipPath id="{clip_id}">')
        defs.append(
            f'<rect x="0" y="{row_y}" width="0" height="{CHAR_H}">'
            f'<animate attributeName="width" from="0" to="{row_w_px}" '
            f'begin="{begin:.3f}s" dur="{row_dur:.3f}s" fill="freeze"/>'
            f"</rect>"
        )
        defs.append("</clipPath>")

        # textLength forces exact pixel width so the grid can't drift out of
        # alignment on renderers whose "monospace" font metrics differ.
        body.append(f'<g clip-path="url(#{clip_id})">')
        body.append(
            f'<text x="0" y="{baseline:.1f}" textLength="{row_w_px}" '
            f'lengthAdjust="spacingAndGlyphs" xml:space="preserve">{esc(row)}</text>'
        )
        body.append("</g>")

        # Cursor block: appears at row start, sweeps left -> right, vanishes at row end.
        body.append(
            f'<rect x="0" y="{row_y}" width="{CHAR_W}" height="{CHAR_H}" '
            f'fill="{CURSOR_COLOR}" opacity="0">'
            f'<animate attributeName="opacity" from="0" to="1" '
            f'begin="{begin:.3f}s" dur="0.01s" fill="freeze"/>'
            f'<animate attributeName="x" from="0" to="{row_w_px}" '
            f'begin="{begin:.3f}s" dur="{row_dur:.3f}s" fill="freeze"/>'
            f'<animate attributeName="opacity" from="1" to="0" '
            f'begin="{(begin + row_dur):.3f}s" dur="0.01s" fill="freeze"/>'
            f"</rect>"
        )

    defs.append("</defs>")
    parts.extend(defs)
    parts.extend(body)
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    src = find_image()
    grid = image_to_grid(src)
    svg = build_svg(grid)
    out_path = os.path.splitext(src)[0] + ".svg"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {out_path}  ({len(grid)} rows x {COLS} cols)")


if __name__ == "__main__":
    main()