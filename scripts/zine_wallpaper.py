#!/usr/bin/env python3
"""Ink & Paper "zine page" wallpaper maker.

Turns any image into a warm ink-and-paper duotone wallpaper with print texture.

  zine_wallpaper.py --all                        every image in ~/Pictures/Wallpapers/source
  zine_wallpaper.py --input art.jpg --mode full
  zine_wallpaper.py --all --seed 7 --size 2560x1440
  zine_wallpaper.py --input art.jpg --number 6   (labels it PNL-06 / No.06)

Modes:
  panel (default)  art in an off-center manga panel on ink, with empty blocks,
                   tiny annotations, a faint big issue number, one red square
  full             art fills the screen, grain and a soft vignette only

Output: ~/Pictures/Wallpapers/<name>-<mode>.png
"""
import argparse
import glob
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

HOME = os.path.expanduser("~")
SOURCE = os.path.join(HOME, "Pictures/Wallpapers/source")
OUTPUT = os.path.join(HOME, "Pictures/Wallpapers")
FONTS = os.path.join(HOME, ".local/share/fonts/ink-paper")

INK = (0x1B, 0x17, 0x14)
INK3 = (0x2F, 0x29, 0x24)
RULE = (0x46, 0x3E, 0x36)
PENCIL = (0x8C, 0x82, 0x73)
PAPER = (0xE6, 0xDE, 0xCD)
RISO_RED = (0xD9, 0x48, 0x3B)

# page colours (art is always inked ink->paper; --light swaps the page around it)
BG, FG, BLOCK, LABEL, LINE = INK, PAPER, INK3, PENCIL, RULE
LIGHT = dict(BG=(0xEC, 0xE5, 0xD5), FG=INK, BLOCK=(0xD8, 0xCD, 0xB6),
             LABEL=(0x7A, 0x70, 0x5F), LINE=(0xB8, 0xAC, 0x94))


# ---------- image helpers ----------------------------------------------------


NAME = os.environ.get("USER", "INK").upper()

def load(path):
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, INK + (255,))
        img = Image.alpha_composite(bg, img)
    return img.convert("RGB")


def trim_bars(img, limit=0.2):
    """Remove flat letterbox bars (solid black or white edges), at most 20% a side."""
    g = np.asarray(img.convert("L"), dtype=np.float32)
    h, w = g.shape

    def flat(line):
        return line.std() < 6 and (line.mean() < 30 or line.mean() > 225)

    top = 0
    while top < h * limit and flat(g[top]):
        top += 1
    bottom = h
    while h - bottom < h * limit and flat(g[bottom - 1]):
        bottom -= 1
    left = 0
    while left < w * limit and flat(g[top:bottom, left]):
        left += 1
    right = w
    while w - right < w * limit and flat(g[top:bottom, right - 1]):
        right -= 1
    return img.crop((left, top, right, bottom))


def duotone(img):
    """Grayscale, a little extra contrast, then map black->ink, white->paper."""
    g = ImageOps.autocontrast(img.convert("L"), cutoff=1)
    g = ImageEnhance.Contrast(g).enhance(1.15)
    t = np.asarray(g, dtype=np.float32)[..., None] / 255.0
    ink, paper = np.array(INK, np.float32), np.array(PAPER, np.float32)
    return Image.fromarray((ink + (paper - ink) * t).round().astype(np.uint8), "RGB")


def entropy(gray):
    hist = np.bincount(gray.ravel(), minlength=256).astype(np.float64)
    p = hist[hist > 0] / hist.sum()
    return float(-(p * np.log2(p)).sum())


def smart_crop(img, w, h, focus=None):
    """Crop to w:h keeping the busiest (highest-entropy) part, then resize.
    focus=(fx, fy) in 0..1 centres the crop there instead."""
    sw, sh = img.size
    target = w / h
    if sw / sh > target:                       # too wide: slide horizontally
        cw, ch = round(sh * target), sh
    else:                                      # too tall: slide vertically
        cw, ch = sw, round(sw / target)
    if focus:
        x = min(max(round(focus[0] * sw - cw / 2), 0), sw - cw)
        y = min(max(round(focus[1] * sh - ch / 2), 0), sh - ch)
        return img.crop((x, y, x + cw, y + ch)).resize((w, h), Image.LANCZOS)
    small = 256 / max(sw, sh)
    gray = np.asarray(img.convert("L").resize(
        (max(1, round(sw * small)), max(1, round(sh * small)))))
    best, best_xy = -1.0, (0, 0)
    steps = 24
    for i in range(steps + 1):
        x = round((sw - cw) * i / steps)
        y = round((sh - ch) * i / steps)
        x0, y0 = round(x * small), round(y * small)
        x1, y1 = round((x + cw) * small), round((y + ch) * small)
        e = entropy(gray[y0:max(y1, y0 + 1), x0:max(x1, x0 + 1)])
        # small pull toward the center so ties don't hug an edge
        e -= 0.15 * abs(i / steps - 0.5)
        if e > best:
            best, best_xy = e, (x, y)
    x, y = best_xy
    return img.crop((x, y, x + cw, y + ch)).resize((w, h), Image.LANCZOS)


def texture(canvas, rng, strength=1.0):
    """Fine film grain, sparse dust specks and a few faint scratches."""
    w, h = canvas.size
    a = np.asarray(canvas, dtype=np.float32)
    grain = rng.normal(0.0, 6.0 * strength, (h, w))
    grain = np.asarray(Image.fromarray(np.clip(grain + 128, 0, 255).astype(np.uint8))
                       .filter(ImageFilter.GaussianBlur(0.4)), np.float32) - 128
    a = np.clip(a + grain[..., None], 0, 255)
    out = Image.fromarray(a.astype(np.uint8), "RGB")

    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(int(w * h / 9000)):        # dust
        x, y = rng.integers(0, w), rng.integers(0, h)
        r = rng.choice([0, 0, 0, 1, 1, 2])
        col = PAPER if rng.random() < 0.6 else INK
        d.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(rng.integers(25, 80)),))
    for _ in range(int(rng.integers(2, 5))):  # scratches, mostly vertical
        x = rng.integers(0, w)
        y0 = rng.integers(0, h // 2)
        length = rng.integers(h // 6, h // 2)
        drift = rng.normal(0, 18)
        d.line((x, y0, x + drift, y0 + length), fill=FG + (int(rng.integers(14, 30)),), width=1)
    return Image.alpha_composite(out.convert("RGBA"), layer).convert("RGB")


def vignette(img, amount=0.45):
    w, h = img.size
    y, x = np.ogrid[:h, :w]
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    t = np.clip((r - 0.35) / 0.65, 0, 1) ** 1.6 * amount
    a = np.asarray(img, np.float32)
    a = a + (np.array(BG, np.float32) - a) * t[..., None]
    return Image.fromarray(a.round().astype(np.uint8), "RGB")


def font(name, size, variation=None):
    path = (glob.glob(os.path.join(FONTS, name)) or [None])[0]
    if not path:
        print(f"  note: font {name} not found in {FONTS}, using default", file=sys.stderr)
        return ImageFont.load_default(size)
    f = ImageFont.truetype(path, size)
    if variation:
        try:
            f.set_variation_by_name(variation)
        except Exception:
            pass
    return f


# ---------- layouts ----------------------------------------------------------

def make_full(src, w, h, rng, issue=1, focus=None):
    art = duotone(smart_crop(src, w, h, focus))
    return texture(vignette(art), rng)


def make_panel(src, w, h, rng, issue=1, focus=None):
    label = f"PNL-{issue:02d} // INK & PAPER"
    canvas = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(canvas, "RGBA")
    s = h / 1200                                # scale for other resolutions
    m = round(70 * s)                           # outer margin
    gut = round(26 * s)                         # gutter between panels

    aspect = src.width / src.height
    cx = int(0.60 * w)                          # panel centred near 60% of the width
    bw = max(2, round(2 * s))
    if aspect > 1.1:
        # Landscape art: one wide panel keeping the art's shape, blocks underneath.
        pw = int(0.62 * w)
        ph = int(min(pw / aspect, 0.62 * h))
        pw = int(min(pw, ph * aspect))
        px = min(max(cx - pw // 2, m), w - m - pw)
        py = m + round(110 * s)
    else:
        # Portrait/square art: a tall panel following the art's shape within limits.
        ph = h - 2 * m
        pw = int(min(max(ph * aspect, 0.30 * w), 0.46 * w))
        px = min(max(cx - pw // 2, m), w - m - pw)
        py = m
    art = duotone(smart_crop(src, pw, ph, focus))
    canvas.paste(art, (px, py))
    d.rectangle((px - bw, py - bw, px + pw + bw - 1, py + ph + bw - 1), outline=FG, width=bw)

    # Empty ink-3 blocks with gutters, like the rest of a comic page.
    if aspect > 1.1:
        by = py + ph + bw + gut
        bh = min(int(0.20 * h), h - m - by)
        if bh > 40 * s:
            split = px - bw + int((pw + 2 * bw) * 0.64)
            d.rectangle((px - bw, by, split - gut // 2, by + bh), fill=BLOCK)
            d.rectangle((split + gut // 2, by, px + pw + bw - 1, by + int(bh * 0.55)), fill=BLOCK)
    else:
        rx = px + pw + bw + gut
        if w - m - rx > 60 * s:                 # tall block on the right, top part
            d.rectangle((rx, py, w - m, py + int(ph * 0.46)), fill=BLOCK)
        lw = int(0.11 * w)                      # small block left of the panel, bottom
        lx = px - bw - gut - lw
        if lx > m:
            d.rectangle((lx, py + ph - int(ph * 0.28), lx + lw, py + ph), fill=BLOCK)

    # Annotations.
    small = font("DepartureMono-Regular.otf", round(13 * s))
    ax = m
    d.text((ax + round(20 * s), m), label, font=small, fill=LABEL)
    sq = round(10 * s)                          # the one riso-red square
    d.rectangle((ax, m + round(2 * s), ax + sq, m + round(2 * s) + sq), fill=RISO_RED)
    d.text((ax, m + round(22 * s)), f"[ {NAME} ] // NO.∞", font=small, fill=LABEL)

    # Leader lines from the left margin into the art, ending in small boxes.
    box = round(12 * s)
    targets = [(px + int(pw * rng.uniform(0.25, 0.45)), py + int(ph * rng.uniform(0.22, 0.38))),
               (px + int(pw * rng.uniform(0.45, 0.70)), py + int(ph * rng.uniform(0.55, 0.72)))]
    pad = round(14 * s)                         # start just past the end of each label
    starts = [(ax + round(20 * s) + small.getlength(label) + pad, m + round(8 * s)),
              (ax + small.getlength(f"[ {NAME} ] // NO.∞") + pad, m + round(30 * s))]
    for (sx, sy), (tx, ty) in zip(starts, targets[: int(rng.integers(1, 3))]):
        d.line((sx, sy, tx - box // 2, ty), fill=LINE, width=1)
        d.rectangle((tx - box // 2, ty - box // 2, tx + box // 2, ty + box // 2), outline=LINE, width=1)
        d.text((tx + box, ty - box), f"0X{int(rng.integers(10, 99))}", font=small, fill=LINE)

    # Big faint issue number in Doto.
    big = font("Doto*.ttf", round(150 * s), "Black")
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((m - round(6 * s), h - m - round(150 * s)), f"No.{issue:02d}",
                               font=big, fill=FG + (34,))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")
    return texture(canvas, rng)


# ---------- CLI --------------------------------------------------------------

def sources(args):
    if args.input:
        return [args.input]
    files = sorted(glob.glob(os.path.join(SOURCE, "*")))
    return [f for f in files if os.path.isfile(f) and not os.path.basename(f).startswith(".")]


def main():
    p = argparse.ArgumentParser(description="Ink & Paper zine-page wallpaper maker")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--input", help="one source image")
    g.add_argument("--all", action="store_true", help=f"every image in {SOURCE}")
    p.add_argument("--mode", choices=["panel", "full"], default="panel")
    p.add_argument("--seed", type=int, default=1, help="same seed = same grain (default 1)")
    p.add_argument("--size", default="1920x1200", help="WIDTHxHEIGHT (default 1920x1200)")
    p.add_argument("--number", type=int, default=1,
                   help="issue number for the first image; --all counts up from it (default 1)")
    p.add_argument("--focus", help="X,Y from 0 to 1: centre the crop here, e.g. 0.6,0.5 (default: automatic)")
    p.add_argument("--out", default=OUTPUT, help=f"output folder (default {OUTPUT})")
    p.add_argument("--name", default=NAME, help="name in the corner label (default: your login name)")
    p.add_argument("--light", action="store_true", help="light-mode page (paper background); saved as *-light.png")
    args = p.parse_args()
    globals()["NAME"] = args.name.upper()
    if args.light:
        globals().update(LIGHT)

    w, h = (int(v) for v in args.size.lower().split("x"))
    focus = tuple(float(v) for v in args.focus.split(",")) if args.focus else None
    os.makedirs(args.out, exist_ok=True)
    files = sources(args)
    if not files:
        sys.exit(f"No images found. Put some in {SOURCE}")
    made = []
    for n, path in enumerate(files, start=args.number):
        try:
            src = trim_bars(load(path))
        except Exception as e:
            print(f"skip {os.path.basename(path)}: not an image ({e.__class__.__name__})")
            continue
        rng = np.random.default_rng(args.seed)
        out = (make_panel if args.mode == "panel" else make_full)(src, w, h, rng, issue=n, focus=focus)
        stem = os.path.splitext(os.path.basename(path))[0]
        dest = os.path.join(args.out, f"{stem}-{args.mode}{'-light' if args.light else ''}.png")
        out.save(dest, optimize=True)
        made.append(dest)
        print(dest)
    if not made:
        sys.exit("Nothing was made.")


if __name__ == "__main__":
    main()
