#!/usr/bin/env python3
"""Turn part of an image into a dot-matrix (braille) portrait for the terminal boot readout.

Each terminal cell holds a 2x4 grid of braille dots, so the dots are evenly spaced like Doto.
Only the inked (dark) parts become dots, like a logo, so the figure reads in both light and
dark mode (the terminal's text colour draws it). Writes portrait.txt.

  dot_portrait.py IMAGE [--crop X0,Y0,X1,Y1] [--cols 34] [--rows 14] [--threshold 0.5]
                        [--lines 1.0] [--invert] [--out DIR] [--preview FILE.png]
--lines thickens thin ink lines (eyes, outlines) so they survive shrinking; 0 turns it off.
--crop takes fractions of the image (0..1), e.g. 0.57,0.27,0.82,0.62.
"""
import argparse
import os

from PIL import Image, ImageFilter, ImageOps

# braille dot bit for each (x, y) position inside a 2x4 cell
BITS = {(0, 0): 0x01, (0, 1): 0x02, (0, 2): 0x04, (1, 0): 0x08,
        (1, 1): 0x10, (1, 2): 0x20, (0, 3): 0x40, (1, 3): 0x80}


def dots(img, cols, rows, threshold, light_dots, lines=1.0):
    w, h = cols * 2, rows * 4
    g = ImageOps.autocontrast(img.convert("L"), cutoff=1)
    scale = max(g.width / w, 1)
    if lines > 0:   # grow dark lines by about half a dot so they don't vanish when shrunk
        k = int(scale * 0.5 * lines) | 1
        if k >= 3:
            g = g.filter(ImageFilter.MinFilter(k))
    g = g.filter(ImageFilter.GaussianBlur(scale * 0.3)).resize((w, h), Image.LANCZOS)
    px = g.load()
    cut = threshold * 255
    lines = []
    for r in range(rows):
        line = ""
        for c in range(cols):
            v = 0
            for (dx, dy), bit in BITS.items():
                on = px[c * 2 + dx, r * 4 + dy] > cut
                if on == light_dots:
                    v |= bit
            line += chr(0x2800 + v) if v else " "
        lines.append(line.rstrip())
    return lines


def preview(lines_dark, lines_light, path):  # same art on both backgrounds
    """Rough PNG of both versions (for checking without opening a terminal)."""
    from PIL import ImageDraw
    cols = max(len(x) for x in lines_dark + lines_light)
    s = 6
    W, H = cols * 2 * s + 20, len(lines_dark) * 4 * s + 20
    im = Image.new("RGB", (W * 2, H))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, H], fill=(27, 23, 20))
    d.rectangle([W, 0, 2 * W, H], fill=(236, 229, 213))
    for ox, lines, col in ((0, lines_dark, (230, 222, 205)), (W, lines_light, (27, 23, 20))):
        for r, line in enumerate(lines):
            for c, ch in enumerate(line):
                v = ord(ch) - 0x2800 if ch != " " else 0
                for (dx, dy), bit in BITS.items():
                    if v & bit:
                        x = ox + 10 + (c * 2 + dx) * s
                        y = 10 + (r * 4 + dy) * s
                        d.ellipse([x, y, x + s - 2, y + s - 2], fill=col)
    im.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--crop", default="0,0,1,1")
    ap.add_argument("--cols", type=int, default=34)
    ap.add_argument("--rows", type=int, default=14)
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--lines", type=float, default=1.0)
    ap.add_argument("--invert", action="store_true", help="dots for the light parts instead")
    ap.add_argument("--out", default=os.path.expanduser("~/.local/share/ink-paper"))
    ap.add_argument("--preview")
    a = ap.parse_args()

    img = Image.open(a.image)
    x0, y0, x1, y1 = (float(v) for v in a.crop.split(","))
    img = img.crop((int(x0 * img.width), int(y0 * img.height), int(x1 * img.width), int(y1 * img.height)))
    art = dots(img, a.cols, a.rows, a.threshold, light_dots=a.invert, lines=a.lines)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "portrait.txt"), "w") as f:
        f.write("\n".join(art) + "\n")
    if a.preview:
        preview(art, art, a.preview)
    print(os.path.join(a.out, "portrait.txt"))


if __name__ == "__main__":
    main()
