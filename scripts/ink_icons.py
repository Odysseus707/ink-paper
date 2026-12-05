#!/usr/bin/env python3
"""Ink & Paper icons: duotone versions of your installed apps' Papirus icons.

Every colour in each icon is mapped by its perceived lightness onto a warm
ink -> paper ramp, like a print. Results go into the user icon theme
~/.local/share/icons/Papirus-Ink (which also turns folders grey).

It also fills gaps in the line-icon theme ~/.local/share/icons/Arcticons-Ink:
apps Arcticons has no icon for get a cream line version of GNOME's own
"symbolic" icon, or failing that an outlined square with the app's initial.

Run it again after installing new apps:
    ~/.local/share/ink-paper/ink_icons.py
Delete ~/.local/share/icons/Papirus-Ink to remove everything.
"""
import configparser
import glob
import os
import re

SRC = "/usr/share/icons/Papirus"
DARK_SRC = "/usr/share/icons/Papirus-Dark"
DST = os.path.expanduser("~/.local/share/icons/Papirus-Ink")
DESKTOP_DIRS = ["/usr/share/applications",
                os.path.expanduser("~/.local/share/applications"),
                "/var/lib/flatpak/exports/share/applications",
                os.path.expanduser("~/.local/share/flatpak/exports/share/applications")]

DARK = (0x2A, 0x24, 0x20)     # darkest tone: still visible on the ink dock
LIGHT = (0xF2, 0xEC, 0xDF)    # paper-hi
HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-zA-Z_-])")


def installed_icon_names():
    names = set()
    for d in DESKTOP_DIRS:
        for f in glob.glob(os.path.join(d, "*.desktop")):
            c = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                c.read(f, encoding="utf-8")
            except Exception:
                continue
            if not c.has_section("Desktop Entry"):
                continue
            e = c["Desktop Entry"]
            icon = e.get("Icon", "")
            if icon and not icon.startswith("/"):
                names.add(icon)
            # window icons are often looked up by the desktop file id too
            names.add(os.path.basename(f)[:-len(".desktop")])
    return names


def lightness(r, g, b):
    """CIE L* (0..1) of an sRGB colour: how light it looks to people."""
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    y = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    lstar = 116 * y ** (1 / 3) - 16 if y > 216 / 24389 else y * 24389 / 27
    return lstar / 100


def ink(match, text):
    start = match.start()
    before = text[max(0, start - 5):start]
    if before.endswith("url(") or before.endswith('ref="'):   # url(#id), href="#id"
        return match.group(0)
    h = match.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    t = min(max((lightness(r, g, b) - 0.08) / 0.86, 0.0), 1.0)
    out = tuple(round(d + (l - d) * t) for d, l in zip(DARK, LIGHT))
    return "#%02x%02x%02x" % out


def recolor(svg):
    return HEX.sub(lambda m: ink(m, svg), svg)


def write_index(dirs):
    src = configparser.ConfigParser(interpolation=None)
    src.optionxform = str
    src.read(os.path.join(DARK_SRC, "index.theme"))
    lines = ["[Icon Theme]", "Name=Papirus-Ink",
             "Comment=Papirus-Dark with grey folders and duotone app icons (Ink & Paper). "
             "Delete this folder to remove.",
             "Inherits=Papirus-Dark,Papirus,hicolor",
             "Directories=" + ",".join(dirs), ""]
    for d in dirs:
        lines.append(f"[{d}]")
        lines += [f"{k}={v}" for k, v in src[d].items()] if src.has_section(d) else []
        lines.append("")
    with open(os.path.join(DST, "index.theme"), "w") as f:
        f.write("\n".join(lines))


# ---------- Arcticons-Ink gap filling ---------------------------------------

ARC = os.path.expanduser("~/.local/share/icons/Arcticons-Ink/scalable/apps")
CREAM = "#E6DECD"
MARK = "<!-- ink-paper fallback -->"
SYMBOLIC_ROOTS = ["/usr/share/icons/hicolor", "/usr/share/icons/Adwaita",
                  "/usr/share/icons/Papirus",
                  "/var/lib/flatpak/exports/share/icons/hicolor",
                  os.path.expanduser("~/.local/share/flatpak/exports/share/icons/hicolor")]


def installed_apps():
    """{icon: (name, aliases)} for every visible app. Aliases are other names
    Arcticons might file the same app under (desktop id, program, short id)."""
    apps = {}
    for d in DESKTOP_DIRS:
        for f in glob.glob(os.path.join(d, "*.desktop")):
            c = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                c.read(f, encoding="utf-8")
            except Exception:
                continue
            if not c.has_section("Desktop Entry"):
                continue
            e = c["Desktop Entry"]
            if e.get("NoDisplay", "false") == "true" or e.get("Hidden", "false") == "true":
                continue
            icon = e.get("Icon", "")
            if icon and not icon.startswith("/"):
                name = e.get("Name", icon)
                desk = os.path.basename(f)[:-len(".desktop")]
                exe = os.path.basename((e.get("Exec", "").split() or [""])[0])
                slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
                aliases = [desk, desk.lower(), e.get("StartupWMClass", "").lower(), exe,
                           icon.lower(), icon.split(".")[-1].lower(), desk.split(".")[-1].lower(),
                           slug, slug.replace("-", ""), slug.replace("-", "_")]
                if exe in ("flatpak", "env", "sh", "bash"):
                    aliases.remove(exe)
                apps[icon] = (name, [a for a in dict.fromkeys(aliases) if a and a != icon])
    return apps


def real_arcticon(name):
    """Path of a genuine Arcticons icon called `name`, or None."""
    path = os.path.join(ARC, name + ".svg")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8", errors="ignore") as f:
        return None if MARK in f.read() else path


def find_symbolic(icon):
    for root in SYMBOLIC_ROOTS:
        hits = glob.glob(f"{root}/**/{icon}-symbolic.svg", recursive=True)
        if hits:
            return os.path.realpath(hits[0])
    return None


def glyph_svg(path):
    """A symbolic icon, recoloured cream and centred on a 48x48 canvas."""
    body = open(path, encoding="utf-8").read()
    body = re.sub(r"<\?xml[^>]*\?>", "", HEX.sub(CREAM, body))
    root = re.search(r"<svg\b[^>]*>", body).group(0)
    w = re.search(r"\swidth=[\"']([\d.]+)", root)
    h = re.search(r"\sheight=[\"']([\d.]+)", root)
    new = re.sub(r"\s(width|height|x|y|fill)=([\"']).*?\2", "", root)
    if "viewBox" not in new:
        new = new.replace("<svg", f'<svg viewBox="0 0 {w.group(1) if w else 16} {h.group(1) if h else 16}"', 1)
    new = new.replace("<svg", f'<svg x="9" y="9" width="30" height="30" fill="{CREAM}"', 1)
    body = body.replace(root, new, 1)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">' + MARK + body + "</svg>")


def letter_svg(name):
    """Outlined square with the app's initial, drawn like Arcticons' lines."""
    letter = next((ch for ch in name if ch.isalnum()), "?").upper()
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">' + MARK +
            f'<rect x="6.5" y="6.5" width="35" height="35" rx="7" fill="none" stroke="{CREAM}" '
            'stroke-width="2" stroke-linejoin="round"/>'
            f'<text x="24" y="31.5" text-anchor="middle" font-family="Departure Mono, monospace" '
            f'font-size="20" fill="{CREAM}">{letter}</text></svg>')


def fill_arcticons_gaps():
    if not os.path.isdir(ARC):
        return
    glyphs, letters, matched = [], [], []
    for icon, (name, aliases) in sorted(installed_apps().items()):
        out = os.path.join(ARC, icon + ".svg")
        if os.path.lexists(out) and real_arcticon(icon):
            continue                              # a real Arcticons icon: keep it
        alias = next((a for a in aliases if real_arcticon(a)), None)
        if alias:                                 # Arcticons has it under another name
            if os.path.lexists(out):
                os.remove(out)
            os.symlink(alias + ".svg", out)
            matched.append(f"{name} ({alias})")
            continue
        sym = find_symbolic(icon)
        try:
            svg = glyph_svg(sym) if sym else letter_svg(name)
        except Exception:
            svg, sym = letter_svg(name), None
        if os.path.lexists(out):
            os.remove(out)
        with open(out, "w", encoding="utf-8") as f:
            f.write(svg)
        (glyphs if sym else letters).append(name)
    print(f"Arcticons-Ink gaps: {len(matched)} matched by other name, "
          f"{len(glyphs)} line glyphs, {len(letters)} letter icons")
    if matched:
        print("  matched: " + ", ".join(matched))
    if glyphs:
        print("  glyphs: " + ", ".join(glyphs))
    if letters:
        print("  letters: " + ", ".join(letters))



def build_paper_twin():
    """Arcticons-Paper: the same icons with ink lines, for light mode."""
    import shutil
    src = os.path.dirname(os.path.dirname(ARC))          # .../Arcticons-Ink
    dst = os.path.join(os.path.dirname(src), "Arcticons-Paper")
    if not os.path.isdir(src):
        return
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True)
    for f in glob.glob(os.path.join(dst, "scalable/*/*.svg")):
        if os.path.islink(f):
            continue
        t = open(f, encoding="utf-8", errors="ignore").read()
        t2 = t.replace(CREAM, "#1B1714").replace(CREAM.lower(), "#1B1714")
        if t2 != t:
            open(f, "w", encoding="utf-8").write(t2)
    idx = os.path.join(dst, "index.theme")
    t = open(idx).read()
    t = t.replace("Name=Arcticons-Ink", "Name=Arcticons-Paper")
    t = t.replace("in paper cream", "in ink (light mode twin of Arcticons-Ink)")
    t = t.replace("Inherits=Papirus-Ink,Papirus-Dark,Papirus,", "Inherits=Papirus,")
    open(idx, "w").write(t)
    print(f"Arcticons-Paper (ink lines for light mode) rebuilt in {dst}")


def main():
    names = installed_icon_names()
    made, apps = 0, set()
    for appdir in sorted(glob.glob(os.path.join(SRC, "*", "apps"))):
        size = appdir.split("/")[-2]
        for name in names:
            src = os.path.join(appdir, name + ".svg")
            if not os.path.exists(src):
                continue
            with open(os.path.realpath(src), encoding="utf-8") as f:
                svg = f.read()
            out_dir = os.path.join(DST, size, "apps")
            os.makedirs(out_dir, exist_ok=True)
            out = os.path.join(out_dir, name + ".svg")
            if os.path.lexists(out):
                os.remove(out)
            with open(out, "w", encoding="utf-8") as f:
                f.write(recolor(svg))
            made += 1
            apps.add(name)
    dirs = sorted(os.path.relpath(p, DST) for p in glob.glob(os.path.join(DST, "*", "*"))
                  if os.path.isdir(p))
    write_index(dirs)
    print(f"{len(apps)} app icons inked ({made} files over all sizes) in {DST}")
    fill_arcticons_gaps()
    build_paper_twin()


if __name__ == "__main__":
    main()
