#!/usr/bin/env python3
"""Build the Ink & Paper pixel cursor themes (set C) as real Xcursor files.

  Ink-Pixel    paper body, ink edge   (dark mode)
  Paper-Pixel  ink body, paper edge   (light mode)

Every cursor is 1-bit pixel art (like Departure Mono) drawn at whole-pixel scales.
Two formats are written, because GNOME uses both:
  cursors_scalable/<name>/  SVG + metadata.json: what GNOME Shell 50+ draws itself
  cursors/<name>            classic Xcursor at 24/48/72/96 px: older apps (GTK3, X11)
Anything not drawn here falls back to Adwaita. Output: ~/.local/share/icons/<theme>/.

Art legend:  O body · X edge · R riso red · . transparent.
Shapes without any X get a 1-pixel edge drawn around them automatically.
"""
import os
import struct

HOME = os.path.expanduser("~")
OUT = os.path.join(HOME, ".local/share/icons")
RED = (217, 72, 59)
THEMES = {
    "Ink-Pixel": ((230, 222, 205), (27, 23, 20)),     # body, edge
    "Paper-Pixel": ((27, 23, 20), (242, 236, 223)),
}
SCALES = (1, 2, 3, 4)
BASE = 24

# ---------------------------------------------------------------- art
ARROW = [
    "X..........",
    "XX.........",
    "XOX........",
    "XOOX.......",
    "XOOOX......",
    "XOOOOX.....",
    "XOOOOOX....",
    "XOOOOOOX...",
    "XOOOOOOOX..",
    "XOOOOOOOOX.",
    "XOOOOOXXXXX",
    "XOOXOOX....",
    "XOX.XOOX...",
    "XX..XOOX...",
    "X....XOOX..",
    ".....XOOX..",
    "......XX...",
]
HAND = [
    "....XX.......",
    "...XOOX......",
    "...XOOX......",
    "...XOOX......",
    "...XOOXXX....",
    "...XOOXOOXXX.",
    "XX.XOOXOOXOOX",
    "XOXXOOOOOOOOX",
    "XOOXOOOOOOOOX",
    ".XOOOOOOOOOOX",
    "..XOOOOOOOOOX",
    "..XOOOOOOOOX.",
    "...XOOOOOOOX.",
    "....XOOOOOX..",
    "....XXXXXXX..",
]
FIST = [
    "...XXXXXXX...",
    "..XOOXOOXOX..",
    "XXXOOXOOXOOX.",
    "XOXOOOOOOOOX.",
    "XOOXOOOOOOOX.",
    ".XOOOOOOOOOX.",
    "..XOOOOOOOOX.",
    "...XOOOOOOX..",
    "...XXXXXXXX..",
]
IBEAM = ["OO.OO"] + ["..O.."] * 11 + ["OO.OO"]
HOURGLASS = [
    "OOOOOOOOO",
    ".OXXXXXO.",
    "..OXXXO..",
    "...OXO...",
    "....O....",
    "...OXO...",
    "..OXXXO..",
    ".OXXXXXO.",
    "OOOOOOOOO",
]
QMARK = [".RR.", "R..R", "..R.", ".R..", "....", ".R.."]


def grid(w, h):
    return [["."] * w for _ in range(h)]


def rows(g):
    return ["".join(r) for r in g]


def ew_resize():
    return ["..O.........O..", ".OO.........OO.", "OOOOOOOOOOOOOOO", ".OO.........OO.", "..O.........O.."]


def transpose(art):
    return ["".join(art[r][c] for r in range(len(art))) for c in range(len(art[0]))]


def mirror(art):
    return [r[::-1] for r in art]


def nwse_resize():
    n = 11
    g = grid(n, n)
    for i in range(n):
        g[i][i] = "O"
    for y in range(n):
        for x in range(n):
            if x + y <= 3 or (n - 1 - x) + (n - 1 - y) <= 3:
                g[y][x] = "O"
    return rows(g)


def move():
    n, c = 15, 7
    g = grid(n, n)
    for i in range(1, n - 1):
        g[i][c] = g[c][i] = "O"
    for d in range(3):
        for k in range(c - d, c + d + 1):
            g[d][k] = g[n - 1 - d][k] = g[k][d] = g[k][n - 1 - d] = "O"
    return rows(g)


def crosshair():
    n, c = 15, 7
    g = grid(n, n)
    for i in list(range(0, 5)) + list(range(10, 15)):
        g[i][c] = g[c][i] = "O"
    g[c][c] = "R"
    return rows(g)


def not_allowed():
    n = 11
    g = grid(n, n)
    for i in range(n):
        g[0][i] = g[n - 1][i] = g[i][0] = g[i][n - 1] = "O"
    for i in range(2, n - 2):
        g[n - 1 - i][i] = "R"
        if i + 1 < n - 2:
            g[n - 1 - i][i + 1] = "R"
    return rows(g)


def hourglass(frame):
    g = [list(r) for r in HOURGLASS]
    top = [(1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (2, 3), (2, 4), (2, 5), (3, 4)]
    bot = [(7, 2), (7, 3), (7, 4), (7, 5), (7, 6), (6, 3), (6, 4), (6, 5), (5, 4)]
    n_top = [9, 6, 3, 0][frame]
    for (r, c) in top[len(top) - n_top:] if n_top else []:
        g[r][c] = "R"
    for (r, c) in bot[:9 - n_top]:
        g[r][c] = "R"
    if frame in (1, 2):
        g[4][4] = "R"
    return rows(g)


def outlined(art):
    """Add a 1px edge (8-neighbour) around body/red pixels, unless the art draws its own."""
    if any("X" in r for r in art) and art is not HOURGLASS and not any(r.startswith("OOOOOOOOO") for r in art):
        return art, (0, 0)
    h, w = len(art), len(art[0])
    g = grid(w + 2, h + 2)
    for y in range(h):
        for x in range(w):
            if art[y][x] != ".":
                g[y + 1][x + 1] = art[y][x]
    for y in range(h + 2):
        for x in range(w + 2):
            if g[y][x] == ".":
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < h + 2 and 0 <= xx < w + 2 and g[yy][xx] in "OR":
                            g[y][x] = "X"
    return rows(g), (1, 1)


def overlay(base, add, ox, oy):
    g = [list(r) for r in base]
    need_w = max(len(g[0]), ox + len(add[0]))
    need_h = max(len(g), oy + len(add))
    for r in g:
        r.extend(["."] * (need_w - len(r)))
    while len(g) < need_h:
        g.append(["."] * need_w)
    for y, r in enumerate(add):
        for x, ch in enumerate(r):
            if ch != ".":
                g[oy + y][ox + x] = ch
    return rows(g)


# name -> (frames, hotspot in the art's own coordinates (before auto edge), anchor)
# anchor "tl": art sits near the top-left of the canvas; "c": centred.
def cursors():
    arrow_q, _ = outlined(QMARK)
    prog = overlay(ARROW, outlined(hourglass(0))[0], 9, 12)
    prog_frames = [overlay(ARROW, outlined(hourglass(f))[0], 9, 12) for f in range(4)]
    return {
        "default": ([ARROW], (0, 0), "tl"),
        "pointer": ([HAND], (4, 0), "tl"),
        "grab": ([HAND], (6, 7), "c"),
        "grabbing": ([FIST], (6, 4), "c"),
        "text": ([IBEAM], (2, 6), "c"),
        "vertical-text": ([transpose(IBEAM)], (6, 2), "c"),
        "wait": ([hourglass(f) for f in range(4)], (4, 4), "c"),
        "progress": (prog_frames or [prog], (0, 0), "tl"),
        "crosshair": ([crosshair()], (7, 7), "c"),
        "not-allowed": ([not_allowed()], (5, 5), "c"),
        "ew-resize": ([ew_resize()], (7, 2), "c"),
        "ns-resize": ([transpose(ew_resize())], (2, 7), "c"),
        "nwse-resize": ([nwse_resize()], (5, 5), "c"),
        "nesw-resize": ([mirror(nwse_resize())], (5, 5), "c"),
        "move": ([move()], (7, 7), "c"),
        "help": ([overlay(ARROW, arrow_q, 11, 10)], (0, 0), "tl"),
    }


ALIASES = {
    "default": ["left_ptr", "arrow", "top_left_arrow", "context-menu", "dnd-move", "dnd-none", "copy", "alias",
                "dnd-copy", "dnd-link", "default"],
    "pointer": ["hand", "hand1", "hand2", "pointing_hand", "e29285e634086352946a0e7090d73106",
                "9d800788f1b08800ae810202380a0822"],
    "grab": ["openhand", "fleur-grab", "5aca4d189052212118709018842178c0"],
    "grabbing": ["closedhand", "dnd-drag", "208530c400c041818281048008011002"],
    "text": ["xterm", "ibeam"],
    "wait": ["watch"],
    "progress": ["left_ptr_watch", "half-busy", "3ecb610c1bf2410f44200f48c40d3599",
                 "00000000000000020006000e7e9ffc3f"],
    "crosshair": ["cross", "tcross", "cell", "plus"],
    "not-allowed": ["no-drop", "crossed_circle", "forbidden", "circle", "dnd-no-drop",
                    "03b6e0fcb3499374a867c041f52298f0"],
    "ew-resize": ["col-resize", "e-resize", "w-resize", "sb_h_double_arrow", "h_double_arrow", "size_hor",
                  "left_side", "right_side", "split_h", "14fef782d02440884392942c11205230"],
    "ns-resize": ["row-resize", "n-resize", "s-resize", "sb_v_double_arrow", "v_double_arrow", "size_ver",
                  "top_side", "bottom_side", "split_v", "2870a09082c103050810ffdffffe0204"],
    "nwse-resize": ["nw-resize", "se-resize", "bd_double_arrow", "size_fdiag", "top_left_corner",
                    "bottom_right_corner", "c7088f0f3e6c8088236ef8e1e3e70000"],
    "nesw-resize": ["ne-resize", "sw-resize", "fd_double_arrow", "size_bdiag", "top_right_corner",
                    "bottom_left_corner", "fcf1c3c7cd4491d801f1e1c78f100000"],
    "move": ["all-scroll", "fleur", "size_all", "4498f0e0c1937ffe01fd06f973665830",
             "9081237383d90e509aa00f00170e968f"],
    "help": ["question_arrow", "whats_this", "left_ptr_help", "d9ce0ab605698f320427677b458ad60b",
             "5c6cd98b3f3ebcb1f9c7f1c204630408"],
}


# ---------------------------------------------------------------- Xcursor writer
def render(art, scale, body, edge, hot, anchor, offset):
    size = BASE * scale
    h, w = len(art), len(art[0])
    if anchor == "tl":
        ox, oy = 2, 2
    else:
        ox, oy = (BASE - w) // 2, (BASE - h) // 2
    px = [[0] * size for _ in range(size)]
    col = {"O": body, "X": edge, "R": RED}
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch in col:
                r, g, b = col[ch]
                v = (0xFF << 24) | (r << 16) | (g << 8) | b
                for yy in range((oy + y) * scale, (oy + y + 1) * scale):
                    for xx in range((ox + x) * scale, (ox + x + 1) * scale):
                        if 0 <= yy < size and 0 <= xx < size:
                            px[yy][xx] = v
    hx = (ox + hot[0] + offset[0]) * scale + scale // 2 * (anchor == "c")
    hy = (oy + hot[1] + offset[1]) * scale + scale // 2 * (anchor == "c")
    data = b"".join(struct.pack("<%dI" % size, *row) for row in px)
    return size, hx, hy, data


def xcursor(images):
    """images: list of (nominal, width, height, xhot, yhot, delay_ms, argb_bytes)."""
    ntoc = len(images)
    out = struct.pack("<4sIII", b"Xcur", 16, 0x10000, ntoc)
    pos = 16 + ntoc * 12
    toc, chunks = b"", b""
    for nominal, w, h, xh, yh, delay, data in images:
        chunk = struct.pack("<9I", 36, 0xFFFD0002, nominal, 1, w, h, xh, yh, delay) + data
        toc += struct.pack("<3I", 0xFFFD0002, nominal, pos)
        chunks += chunk
        pos += len(chunk)
    return out + toc + chunks


# every name GNOME Shell 51 asks for (its built-in Adwaita set) -> our drawing
SHELL_NAMES = {
    "default": "default", "X_cursor": "default", "alias": "default", "copy": "default",
    "context-menu": "default", "dnd-ask": "default", "zoom-in": "default", "zoom-out": "default",
    "pointer": "pointer", "grab": "grab", "grabbing": "grabbing", "help": "help",
    "text": "text", "vertical-text": "vertical-text", "wait": "wait", "progress": "progress",
    "crosshair": "crosshair", "cell": "crosshair", "not-allowed": "not-allowed", "no-drop": "not-allowed",
    "move": "move", "all-scroll": "move", "all-resize": "move",
    "ew-resize": "ew-resize", "col-resize": "ew-resize", "e-resize": "ew-resize", "w-resize": "ew-resize",
    "ns-resize": "ns-resize", "row-resize": "ns-resize", "n-resize": "ns-resize", "s-resize": "ns-resize",
    "nwse-resize": "nwse-resize", "nw-resize": "nwse-resize", "se-resize": "nwse-resize",
    "nesw-resize": "nesw-resize", "ne-resize": "nesw-resize", "sw-resize": "nesw-resize",
}


def svg_frame(art, body, edge, anchor):
    """Pixel art -> SVG on a 24x24 canvas (crisp edges, one rect per horizontal run)."""
    h, w = len(art), len(art[0])
    ox, oy = (2, 2) if anchor == "tl" else ((BASE - w) // 2, (BASE - h) // 2)
    hexc = {"O": "#%02X%02X%02X" % body, "X": "#%02X%02X%02X" % edge, "R": "#%02X%02X%02X" % RED}
    rects = []
    for y, row in enumerate(art):
        x = 0
        while x < w:
            ch = row[x]
            if ch in hexc:
                x2 = x
                while x2 < w and row[x2] == ch:
                    x2 += 1
                rects.append(f'<rect x="{ox + x}" y="{oy + y}" width="{x2 - x}" height="1" fill="{hexc[ch]}"/>')
                x = x2
            else:
                x += 1
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{BASE}" height="{BASE}" '
            f'viewBox="0 0 {BASE} {BASE}" shape-rendering="crispEdges">' + "".join(rects) + "</svg>\n"), (ox, oy)


def build_scalable(root, body, edge):
    import json
    import shutil
    sdir = os.path.join(root, "cursors_scalable")
    shutil.rmtree(sdir, ignore_errors=True)
    os.makedirs(sdir)
    drawn = cursors()
    for name, (frames, hot, anchor) in drawn.items():
        d = os.path.join(sdir, name)
        os.makedirs(d)
        meta = []
        for i, art in enumerate(frames):
            art2, off = outlined(art)
            svg, (ox, oy) = svg_frame(art2, body, edge, anchor)
            fn = f"{name}-{i + 1:02d}.svg" if len(frames) > 1 else f"{name}.svg"
            with open(os.path.join(d, fn), "w") as f:
                f.write(svg)
            c = 0.5 if anchor == "c" else 0
            entry = {"filename": fn, "hotspot_x": ox + hot[0] + off[0] + c,
                     "hotspot_y": oy + hot[1] + off[1] + c, "nominal_size": BASE}
            if len(frames) > 1:
                entry["delay"] = 220
            meta.append(entry)
        with open(os.path.join(d, "metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
    for name, target in SHELL_NAMES.items():
        if name not in drawn:
            os.symlink(target, os.path.join(sdir, name))
    return len(os.listdir(sdir))


def build(theme, body, edge):
    root = os.path.join(OUT, theme)
    cdir = os.path.join(root, "cursors")
    os.makedirs(cdir, exist_ok=True)
    for f in os.listdir(cdir):
        os.remove(os.path.join(cdir, f))
    for name, (frames, hot, anchor) in cursors().items():
        images = []
        for scale in SCALES:
            for art in frames:
                art2, off = outlined(art)
                size, hx, hy, data = render(art2, scale, body, edge, hot, anchor, off)
                images.append((size, size, size, hx, hy, 220 if len(frames) > 1 else 0, data))
        with open(os.path.join(cdir, name), "wb") as f:
            f.write(xcursor(images))
        for alias in ALIASES.get(name, []):
            if alias != name and not os.path.lexists(os.path.join(cdir, alias)):
                os.symlink(name, os.path.join(cdir, alias))
    build_scalable(root, body, edge)
    with open(os.path.join(root, "index.theme"), "w") as f:
        f.write(f"[Icon Theme]\nName={theme}\nComment=Ink & Paper pixel cursors\nInherits=Adwaita\n")
    return root


if __name__ == "__main__":
    for theme, (body, edge) in THEMES.items():
        root = build(theme, body, edge)
        print(root, len(os.listdir(os.path.join(root, "cursors"))), "classic +",
              len(os.listdir(os.path.join(root, "cursors_scalable"))), "scalable cursor names")
