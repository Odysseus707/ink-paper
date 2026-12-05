#!/usr/bin/python3 -I
"""Ink & Paper: "Now Playing" HUD widget helper (used by Desktop Widgets).

    nowplaying.py title | artist | bar | head | controls
    nowplaying.py inkplayer:prev | inkplayer:toggle | inkplayer:next

The "controls" line is three links; clicking one opens an inkplayer: link,
which ~/.local/share/applications/ink-player.desktop hands back to this
script to skip or pause.

Prints one line for the desktop widget, or exits 1 when nothing is playing
(the widget then hides that line). "head" also keeps an inked copy of the
album cover at ~/.cache/ink-paper/cover.png for the widget's image.
Works with Spotify first, then any other MPRIS player (Firefox, mpv...).
"""
import os
import sys
import urllib.request

from gi.repository import Gio, GLib

CACHE = os.path.expanduser("~/.cache/ink-paper")
COVER = os.path.join(CACHE, "cover.png")
STAMP = os.path.join(CACHE, "cover.url")
INK, PAPER = (0x1B, 0x17, 0x14), (0xE6, 0xDE, 0xCD)
SIZE = 132


def bus_call(bus, dest, path, iface, method, args=None):
    return bus.call_sync(dest, path, iface, method, args, None,
                         Gio.DBusCallFlags.NONE, 500, None).unpack()


def find_player():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    names = [n for n in bus_call(bus, "org.freedesktop.DBus", "/org/freedesktop/DBus",
                                 "org.freedesktop.DBus", "ListNames")[0]
             if n.startswith("org.mpris.MediaPlayer2.")]
    names.sort(key=lambda n: (".spotify" not in n, n))
    fallback = None
    for n in names:
        try:
            props = bus_call(bus, n, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties",
                             "GetAll", GLib.Variant("(s)", ("org.mpris.MediaPlayer2.Player",)))[0]
        except GLib.Error:
            continue
        props["_bus"] = n
        if props.get("PlaybackStatus") == "Playing":
            return props
        if props.get("PlaybackStatus") == "Paused" and fallback is None:
            fallback = props
    return fallback


ACTIONS = {"prev": "Previous", "toggle": "PlayPause", "next": "Next"}


def control(action):
    p = find_player()
    if not p or action not in ACTIONS:
        sys.exit(1)
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    bus_call(bus, p["_bus"], "/org/mpris/MediaPlayer2",
             "org.mpris.MediaPlayer2.Player", ACTIONS[action])


def clock(us):
    s = max(0, int(us // 1_000_000))
    return f"{s // 60}:{s % 60:02d}"


def placeholder():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (SIZE, SIZE), INK)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, SIZE - 1, SIZE - 1], outline=(0x46, 0x3E, 0x36))
    d.line([0, 0, SIZE - 1, SIZE - 1], fill=(0x46, 0x3E, 0x36))
    d.line([0, SIZE - 1, SIZE - 1, 0], fill=(0x46, 0x3E, 0x36))
    return im


def update_cover(url):
    os.makedirs(CACHE, exist_ok=True)
    try:
        old = open(STAMP).read()
    except OSError:
        old = None
    if old == url and os.path.exists(COVER):
        return
    from PIL import Image, ImageOps
    im = None
    if url.startswith(("https://", "http://", "file://")):
        try:
            tmp = os.path.join(CACHE, "cover.dl")
            with urllib.request.urlopen(url, timeout=4) as r, open(tmp, "wb") as f:
                f.write(r.read())
            src = ImageOps.exif_transpose(Image.open(tmp)).convert("L")
            src = ImageOps.fit(src, (SIZE, SIZE), Image.LANCZOS)
            src = ImageOps.autocontrast(src, cutoff=1)
            im = ImageOps.colorize(src, INK, PAPER)
        except Exception:
            im = None
    (im or placeholder()).save(COVER + ".tmp.png")
    os.replace(COVER + ".tmp.png", COVER)
    with open(STAMP, "w") as f:
        f.write(url)


def cover_for(url):
    """Inked cover for one art URL, cached by URL; prints its path."""
    import hashlib
    from PIL import Image, ImageOps
    d = os.path.join(CACHE, "covers")
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, hashlib.sha1(url.encode()).hexdigest()[:16] + ".png")
    if os.path.exists(out):
        return out
    im = None
    if url.startswith(("https://", "http://", "file://")):
        try:
            url = url.replace("ab67616d0000b273", "ab67616d00001e02")  # 300px Spotify art
            import io, subprocess          # curl: Python's urllib stalls ~8s here
            data = subprocess.run(["curl", "-sfL", "--max-time", "5", url],
                                  capture_output=True, check=True).stdout
            src = Image.open(io.BytesIO(data))
            src = ImageOps.exif_transpose(src).convert("L")
            src = ImageOps.fit(src, (SIZE * 2, SIZE * 2), Image.LANCZOS)
            src = ImageOps.autocontrast(src, cutoff=1)
            im = ImageOps.colorize(src, INK, PAPER)
        except Exception:
            im = None
    (im or placeholder()).save(out + ".tmp.png")
    os.replace(out + ".tmp.png", out)
    return out


def lyrics_for(artist, title, album, seconds):
    """Synced lyrics from lrclib.net (cached): {"instrumental": bool, "lines": [[ms, text], ...]}."""
    import hashlib, json, re, subprocess
    d = os.path.join(CACHE, "lyrics")
    os.makedirs(d, exist_ok=True)
    key = "v2-" + hashlib.sha1(f"{artist}|{title}".lower().encode()).hexdigest()[:16]
    path = os.path.join(d, key + ".json")
    if os.path.exists(path):
        return json.load(open(path))

    def get(endpoint, **params):
        args = ["curl", "-sfG", "--max-time", "6", "-A", "ink-player (GNOME desktop widget)",
                f"https://lrclib.net/api/{endpoint}"]
        for k, v in params.items():
            if v:
                args += ["--data-urlencode", f"{k}={v}"]
        r = subprocess.run(args, capture_output=True)
        return json.loads(r.stdout) if r.returncode == 0 and r.stdout else None

    try:
        dur = round(float(seconds or 0))
    except ValueError:
        dur = 0
    hit = None
    try:
        hit = get("get", artist_name=artist, track_name=title, album_name=album,
                  duration=dur or "")
        if not hit or not (hit.get("syncedLyrics") or hit.get("instrumental")):
            results = get("search", artist_name=artist, track_name=title) or []
            results = [r for r in results if r.get("syncedLyrics")]
            if dur:
                results.sort(key=lambda r: abs((r.get("duration") or 0) - dur))
            hit = results[0] if results else hit
    except Exception:
        return {"instrumental": False, "lines": [], "error": True}   # offline: don't cache

    lines = []
    for raw in ((hit or {}).get("syncedLyrics") or "").splitlines():
        m = re.match(r"\[(\d+):(\d+(?:\.\d+)?)\]\s*(.*)", raw)
        if m:
            start = round((int(m[1]) * 60 + float(m[2])) * 1000)
            body = m[3]
            # enhanced LRC: "<00:12.34> word <00:12.80> word" gives real word timing
            tags = list(re.finditer(r"<(\d+):(\d+(?:\.\d+)?)>\s*([^<]*)", body))
            if tags:
                words = []
                for t in tags:
                    for w in t[3].split():
                        words.append([round((int(t[1]) * 60 + float(t[2])) * 1000), w])
                text = " ".join(w for _, w in words)
                lines.append([start, text, words])
            else:
                lines.append([start, body.strip()])
    out = {"instrumental": bool((hit or {}).get("instrumental")), "lines": lines}
    json.dump(out, open(path, "w"))
    return out


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "title"
    if what == "lyrics":                     # used by the ink-player extension
        import json
        print(json.dumps(lyrics_for(*(sys.argv[2:6] + [""] * 4)[:4])))
        return
    if what == "cover":                      # used by the ink-player extension
        print(cover_for(sys.argv[2] if len(sys.argv) > 2 else ""))
        return
    if what.startswith("inkplayer:"):
        control(what.split(":", 1)[1].strip("/"))
        return
    p = find_player()
    if not p:
        if what == "head":
            update_cover("")
        sys.exit(1)
    meta = p.get("Metadata", {})
    playing = p.get("PlaybackStatus") == "Playing"
    if what == "head":
        update_cover(meta.get("mpris:artUrl", ""))
        print("// NOW PLAYING" if playing else "// PAUSED")
    elif what == "title":
        t = meta.get("xesam:title", "") or "—"
        print(t if len(t) <= 26 else t[:25] + "…")
    elif what == "artist":
        a = ", ".join(meta.get("xesam:artist", []) or []) or meta.get("xesam:album", "")
        print((a if len(a) <= 30 else a[:29] + "…").upper())
    elif what == "bar":
        length, pos = meta.get("mpris:length", 0) or 0, p.get("Position", 0) or 0
        cells = 18
        filled = round(cells * pos / length) if length else 0
        print(f"[{'█' * filled}{'░' * (cells - filled)}] {clock(pos)}/{clock(length)}")
    elif what == "controls":
        mid = "PAUSE" if playing else "PLAY "
        print(f'<a href="inkplayer:prev">[ PREV ]</a>  '
              f'<a href="inkplayer:toggle">[ {mid} ]</a>  '
              f'<a href="inkplayer:next">[ NEXT ]</a>')


if __name__ == "__main__":
    main()
