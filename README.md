# Ink & Paper

A warm-monochrome GNOME rice for Fedora: manga / risograph zine meets a NieR:Automata HUD.
Ink-brown and paper-cream instead of black and white, dot-matrix clock, line icons,
hairline boxes, inverted menu highlights, and a Now Playing panel with synced lyrics.

| | |
|---|---|
| Palette | ink `#1B1714` · ink-2 `#241F1B` · ink-3 `#2F2924` · rule `#463E36` · pencil `#8C8273` · paper `#E6DECD` · riso-red `#D9483B` |
| Fonts | [Doto](https://github.com/oliverlalan/Doto) (clock), [Departure Mono](https://departuremono.com) (UI), Adwaita Mono (symbols) |
| Made for | Fedora 45, GNOME Shell 51, Wayland |

## What you get

- **Desktop:** big Doto clock + date (Desktop Widgets), zine-style wallpapers made from your own images.
- **Now Playing panel** (own extension, `ink-player@ink-paper.local`): inked album cover, synced lyrics from
  [LRCLIB](https://lrclib.net) with the current line in focus, neighbours blurred and the sung word in bold,
  progress bar, ⏮ ⏸ ⏭ buttons. Works with Spotify, Firefox, mpv and any MPRIS player.
- **Top bar:** no clock, a music island in the middle (Dynamic Music Pill), Ink-HUD shell theme:
  hairline menus, cream inverted highlights, Doto lock-screen clock.
- **Windows:** cream "paper label" title bars, square corners with a hairline edge, ink-dot window buttons
  on the left; adw-gtk3 + libadwaita recoloured to ink/paper;
  Glide open/close animation (Burn My Windows), slightly faster animations.
- **Ink HUD** (own extension, `ink-hud@ink-paper.local`): NieR-style corner brackets around the focused
  window and an info strip under it (app, size, workspace, RAM, time). Works for every app.
- **Dock:** Dash to Dock at the bottom, translucent ink, auto-hide; Blur my Shell.
- **Icons:** Arcticons line icons recoloured to paper cream; apps it lacks get GNOME's line glyph or
  a lettered square in the same style.
- **Terminal:** Ptyxis "Ink & Paper" palette.
- **Spotify (optional):** Spicetify theme in the same palette.
- **VS Code (optional):** Ink & Paper colour theme, Departure Mono, minimal icons.

## Install

```bash
git clone <this repo> ~/ink-paper
cd ~/ink-paper
./ink-paper install            # add --spotify and/or --vscode to theme those too
ink-paper on
```
Then log out and back in. If packages are missing, `install` prints the one `sudo dnf install ...`
line to run yourself; nothing in here ever runs sudo.

Everything is user-level: files go in `~/.local/share`, `~/.config` and GNOME settings. Nothing in
`/usr`, `/etc`, GRUB, drivers or SELinux is touched.

## Light & dark

Two moods that follow GNOME's own **Dark Style** switch (Quick Settings, or Settings → Appearance):

- **Ink & Paper** (dark): ink windows, cream title bars, cream line icons, dark zine wallpaper.
- **Paper & Ink** (light): paper windows, ink title bars, ink line icons, paper zine wallpaper.

GTK4 apps, the terminal, VS Code, Spotify, the wallpaper and the two Ink extensions switch by themselves;
Ink HUD runs `ink-paper sync-mode` for the rest (shell theme, icons, clock, dock, GTK3 apps, music island).
From a terminal: `ink-paper light` / `ink-paper dark`. Make light wallpapers with `ink-paper wallpaper --all --light`.

## Everyday use

```bash
ink-paper on          # switch the look on (remembers your current settings first)
ink-paper off         # put everything back exactly as it was
ink-paper status      # what's installed, on or off
ink-paper wallpaper --all          # turn images in ~/Pictures/Wallpapers/source into zine wallpapers
ink-paper wallpaper --input art.jpg --number 6 --focus 0.6,0.5 --name YOURNAME
ink-paper set-wallpaper ~/Pictures/Wallpapers/art-panel.png
ink-paper uninstall   # turn off and remove the installed files
```
New apps get matching icons automatically (a small watcher, `ink-icons.path`, reruns
`~/.local/share/ink-paper/ink_icons.py` a few seconds after an install).
After a Spotify update resets its theme, run `spicetify backup apply`.

## Login screen (optional, manual)

The login screen is a system file, so it is not part of this repo. Use the Flathub app
*Login Manager Settings* (`io.github.realmazharhussain.GdmSettings`): Appearance → Background →
Image → a `--mode full` wallpaper → Apply. Its menu has *Reset settings* to undo.

## Credits & licences

Code in this repo: MIT (see LICENSE). Downloaded at install time, not included here:
Doto and Departure Mono (SIL OFL 1.1), Arcticons (GPL-3.0), Papirus (GPL-3.0, from Fedora),
extensions from extensions.gnome.org (their own licences), Spicetify (LGPL-2.1).
Lyrics come from LRCLIB; only song title, artist, album and length are sent.
Wallpaper art is yours to supply; none is included.
