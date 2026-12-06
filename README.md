<p align="center">
  <img src="docs/img/hero.png" alt="Ink & Paper — a warm-monochrome GNOME rice" width="100%">
</p>

<p align="center">
  <b>A warm-monochrome GNOME rice for Fedora: manga zine meets NieR:Automata HUD.</b><br>
  Ink-brown and paper-cream instead of black and white. Dot-matrix numbers, pixel type, hairlines,
  one red accent. Dark <i>and</i> light, on one switch.
</p>

<p align="center">
  <code>Fedora 45</code> · <code>GNOME Shell 51</code> · <code>Wayland</code> · <code>user-level only</code> · <code>one-command on / off</code>
</p>

---

## The desktop

<img src="docs/img/desktop.png" alt="Desktop: dot-matrix clock, Now Playing panel with lyrics, zine wallpaper, music island, dock" width="100%">

A desktop that reads like a page from a zine: a **dot-matrix clock**, a **Now Playing** panel with synced
lyrics, a **music island** in the top bar where the clock used to be, a translucent **dock**, and a
wallpaper laid out as a numbered comic panel.

---

## Palette

<img src="docs/img/palette.png" alt="Ink & Paper dark palette and Paper & Ink light palette" width="100%">

Two mirrored palettes. Warm blacks and warm creams, never pure `#000`/`#FFF`.
**Riso red** is the only colour, and it is used about once per screen.

| role | dark · *Ink & Paper* | light · *Paper & Ink* |
|---|---|---|
| background | `#1B1714` ink | `#ECE5D5` paper |
| surfaces | `#241F1B` · `#2F2924` | `#E3DAC7` · `#D8CDB6` |
| hairlines | `#463E36` rule | `#B8AC94` rule |
| secondary text | `#8C8273` pencil | `#7A705F` pencil |
| text | `#E6DECD` paper | `#1B1714` ink |
| accent | `#D9483B` riso red | `#C23A2E` riso red |

---

## Type

<img src="docs/img/type.png" alt="Doto, Departure Mono and Adwaita Mono specimens" width="100%">

- **[Doto](https://github.com/oliverlalan/Doto)**: dot-matrix display face for every big number (clock, workspace stamp, lock screen, wallpaper issue numbers).
- **[Departure Mono](https://departuremono.com)**: pixel monospace for the whole UI, terminal and editor.
- **Adwaita Mono**: only for the media symbols the pixel font doesn't have.

**Design rules:** hairlines over shadows · square corners (2px at most) · selection is *inversion*
(paper on ink, ink on paper) · labels read like HUD readouts: `// NOW PLAYING`, `-- FILES --`, `PNL-03`.

---

## Windows

<img src="docs/img/windows.png" alt="Window anatomy in dark and light: paper-label title bar, corner brackets, info strip" width="100%">

- **Paper-label title bars.** Dark mode puts a cream label on an ink window; light mode inverts it. Window buttons are ink (or paper) dots on the left.
- **Square corners and a hairline edge** that fades on unfocused windows.
- **Corner brackets** mark the focused window like a targeting reticle (Ink HUD).
- **An info strip** hangs under it with the app, size, workspace, RAM and time.

Brackets and strip are drawn by GNOME Shell, so they work for *every* app: Firefox, VS Code and Spotify included.

---

## Motion

| lock-on | open · close | workspaces |
|:---:|:---:|:---:|
| <img src="docs/img/lock-on.gif" alt="Brackets fly from one window to the next" width="100%"> | <img src="docs/img/open-close.gif" alt="CRT switch-on and riso-red glitch" width="100%"> | <img src="docs/img/workspace-stamp.gif" alt="Big dot-matrix workspace number" width="100%"> |
| switching windows: the brackets fly to the new window and lock on | windows open like a CRT switching on and close with a riso-red signal glitch | a dot-matrix page number stamps the screen |

*(Animations above are illustrations of the effects.)*

---

## Now Playing

<img src="docs/img/now-playing.png" alt="Ink Player panel in dark and light, with cover, lyrics, progress and controls" width="100%">

**Ink Player** is a small GNOME Shell extension in this repo:

- **Inked album cover**: every cover is redrawn as an ink→paper duotone.
- **Synced lyrics** from [LRCLIB](https://lrclib.net). The current line is in focus, the neighbouring lines are blurred, and the word being sung is in **bold**.
- **Live updates**: it listens to the player instead of polling, so the cover and title change the instant the song does.
- **`[▮▮▮▮░░░░]` progress** and boxed ⏮ ⏸ ⏭ buttons that invert on hover.
- Works with **any MPRIS player**: Spotify, Firefox, mpv…

---

## Icons

<img src="docs/img/icons.png" alt="Arcticons recoloured to cream (dark) and ink (light)" width="100%">

[Arcticons](https://codeberg.org/Arcticons/Arcticons-Linux) line icons recoloured to the palette: cream lines in dark mode, ink lines in light.
- **Gaps are filled in the same style.** Apps Arcticons doesn't cover first try other names, then GNOME's own line glyph, then a lettered square.
- **New apps get theirs automatically.** A small watcher rebuilds icons a few seconds after any install.

---

## Terminal & typing

<img src="docs/img/terminal.png" alt="Ptyxis in dark and light: boot readout, bracket prompt, ink ls colours" width="100%">

- **Boot readout**: every new terminal opens with a `PNL-00 // TERMINAL` readout (OS, uptime, CPU, temperature, RAM, disk) and a dot-matrix **I&P**. It's plain bash reading `/proc`, so there's no delay.
- **Dot portrait**: like Fedora's logo, but drawn from *your* wallpaper. `ink-paper portrait art.jpg --crop 0.58,0.27,0.81,0.64` turns the inked part of an image into braille dots (2×4 per character, evenly spaced like Doto), which sit beside the readout.
- **Ink `ls` colours**: folders in bold, programs underlined in tan, links faint, broken links red. No more bright blue and green.
- **Calm terminal**: a steady block cursor, no beep, solid ink background and a little more padding.

### Three prompts

<img src="docs/img/prompts.png" alt="Prompt styles A bracket, B HUD strip, C minimal, in dark and light" width="100%">

Each one shows git status (red `*` when you have changes), a red `× code` when a command fails, and `took 12s` for slow commands.
Switch with `ink-paper prompt A|B|C`.

| fish: ghost suggestions | a red caret that fades |
|:---:|:---:|
| <img src="docs/img/fish-typing.gif" alt="fish suggests the rest of a command in grey; typos turn red" width="100%"> | <img src="docs/img/caret.gif" alt="Riso-red text caret with a slow soft blink" width="100%"> |
| with `fish` installed, the terminal suggests the rest of a command from your history (→ to accept) and turns typos red before you press Enter | everywhere you type, the caret is riso red with a slow, soft fade; VS Code gets the same smooth blink |

---

## Cursors

<img src="docs/img/cursors.png" alt="Ink-Pixel and Paper-Pixel cursor themes" width="100%">

Hard 1-bit pixel cursors to match Departure Mono, drawn by `scripts/make_cursors.py` straight into
Xcursor files at whole-pixel sizes (no blur at any size). Cream with an ink edge in dark mode, ink with
a paper edge in light mode, with riso red reserved for "busy" sand, the crosshair centre and "not allowed".
GNOME Shell 50+ draws cursors from SVGs (`cursors_scalable/`), older apps use classic Xcursor files, so both are written.
Anything not drawn falls back to Adwaita. For chunkier pixels: `gsettings set org.gnome.desktop.interface cursor-size 48`.


**Mouse interactions**
- **Click spark**: four tiny HUD brackets snap shut wherever you left-click (Ink HUD), echoing the window lock-on.
- **Find my cursor**: press **Ctrl** and square ripples pulse out from the pointer (GNOME's locate-pointer, restyled).
- **Drag-select box**: the rectangle you drag in Files is a square hairline with a faint fill.

---

## Wallpapers

| dark | light |
|:---:|:---:|
| <img src="docs/img/wallpaper-dark.png" alt="Zine wallpaper, dark" width="100%"> | <img src="docs/img/wallpaper-light.png" alt="Zine wallpaper, light" width="100%"> |

`ink-paper wallpaper` turns **any image** into a numbered zine page:
- the art is inked as a duotone and framed as a comic panel
- grain, dust and scratches are added
- ink blocks fill the gutters, with a `PNL-07` label, leader lines to `0X37` callouts and a big dot-matrix issue number

Every wallpaper gets a light twin, and GNOME swaps them with the mode. *(Art above is a generated demo; bring your own.)*

```bash
ink-paper wallpaper --all                        # every image in ~/Pictures/Wallpapers/source
ink-paper wallpaper --all --light                # their light-mode twins
ink-paper wallpaper --input art.jpg --number 6 --focus 0.6,0.5 --name YOURNAME
ink-paper wallpaper --input art.jpg --mode full  # full-bleed version (great for the login screen)
```

---

## Everything that's themed

| | |
|---|---|
| **Shell** | Ink-HUD / Paper-HUD shell theme: hairline menus, inverted highlights, square quick-settings toggles, Doto lock-screen clock |
| **Top bar** | clock removed; Dynamic Music Pill as a centred music island |
| **Desktop** | Doto clock + date (Desktop Widgets), Ink Player, zine wallpaper |
| **Windows** | libadwaita + adw-gtk3 recoloured, paper-label title bars, square corners |
| **HUD** | Ink HUD: focus brackets, info strip, lock-on, workspace stamp |
| **Motion** | Burn My Windows: CRT-on open, riso-red glitch close; slightly faster animations |
| **Dock** | Dash to Dock at the bottom, translucent, auto-hide; Blur my Shell |
| **Icons** | Arcticons-Ink / Arcticons-Paper + automatic gap filling |
| **Terminal** | Ptyxis palette with light and dark halves, boot readout, 3 prompts (bash + fish), ink `ls` colours |
| **Cursors** | Ink-Pixel / Paper-Pixel 1-bit pixel cursor themes, follow light/dark |
| **Typing** | riso-red caret with a slow fading blink in GTK apps and VS Code |
| **VS Code** *(optional)* | *Ink & Paper* / *Paper & Ink* themes, Departure Mono, minimal icons |
| **Spotify** *(optional)* | Spicetify theme in both modes |

---

## Light & dark

Everything follows GNOME's own **Dark Style** switch (Quick Settings or Settings → Appearance),
or run `ink-paper light` / `ink-paper dark`. GTK4 apps, the terminal, VS Code, Spotify, the wallpaper
and the Ink extensions switch on their own. Ink HUD runs `ink-paper sync-mode` for the rest (shell theme,
icons, clock, dock, GTK3 apps, music island).

---

## Install

```bash
git clone https://github.com/Odysseus707/ink-paper ~/ink-paper
cd ~/ink-paper
./ink-paper install            # add --spotify and/or --vscode to theme those too
# optional, for typing suggestions in the terminal: sudo dnf install fish
ink-paper on
```
Then log out and back in. If packages are missing, `install` prints the one `sudo dnf install ...`
line to run yourself. Nothing here ever runs sudo.

Everything is **user-level**: files go in `~/.local/share`, `~/.config` and GNOME settings. Nothing in
`/usr`, `/etc`, GRUB, drivers or SELinux is touched, so Fedora updates stay safe.

## Everyday use

```bash
ink-paper on          # switch the look on (remembers your current settings first)
ink-paper off         # put everything back exactly as it was
ink-paper light|dark  # switch mode (same as GNOME's Dark Style toggle)
ink-paper status      # what's installed, on or off, which mode
ink-paper prompt B    # terminal prompt: A bracket · B HUD strip · C minimal
ink-paper set-wallpaper ~/Pictures/Wallpapers/art-panel.png
ink-paper uninstall   # turn off and remove the installed files
```
After a Spotify update resets its theme, run `spicetify backup apply`.

## Login screen (optional, manual)

The login screen is a system file, so this repo never touches it. It does build a theme for it:
`ink-paper gdm-theme` makes **Ink-HUD-GDM**, a standalone version of Ink-HUD (GNOME's dark theme +
Ink-HUD + square, hairline login-box styles merged into one file). Plain Ink-HUD can't be used there,
because it builds on the very theme the login screen tool replaces.

That app only lists themes from system folders, so first copy it there yourself (undo with
`sudo rm -r /usr/local/share/themes/Ink-HUD-GDM`):
```bash
sudo install -d /usr/local/share/themes && sudo cp -r ~/.local/share/themes/Ink-HUD-GDM /usr/local/share/themes/
```
Then in the Flathub app *Login Manager Settings* (`io.github.realmazharhussain.GdmSettings`):
Appearance → Shell theme → **Ink-HUD-GDM**, and Background → Image → a `--mode full` wallpaper → Apply.
Its menu has *Reset settings* to undo. The login screen can't read fonts from your home folder,
so it uses Adwaita Mono unless you install Doto and Departure Mono system-wide.

## Repo layout

```
ink-paper                 the CLI: install / on / off / light / dark / wallpaper …
config/                   GTK3 + GTK4 css, Ptyxis palette, window animations, icon watcher
dconf/ink-paper.ini       every GNOME + extension setting the look uses
extensions/               Ink Player (Now Playing) and Ink HUD (brackets, strip, stamp)
themes/                   Ink-HUD (dark) and Paper-HUD (light) shell themes
scripts/                  zine_wallpaper.py, ink_icons.py, nowplaying.py, dot_portrait.py,
                          make_cursors.py, make_gdm_theme.py
shell/                    terminal: prompt (bash + fish), boot readout
spotify/  vscode/         optional app themes
```

## Credits & licences

Code in this repo: MIT (see [LICENSE](LICENSE)). Downloaded at install time, not included here:
Doto and Departure Mono (SIL OFL 1.1), Arcticons (GPL-3.0), Papirus (GPL-3.0, from Fedora),
extensions from extensions.gnome.org (their own licences), Spicetify (LGPL-2.1).
Lyrics come from LRCLIB; only song title, artist, album and length are sent.
README images are rendered design sheets; wallpaper art is yours to supply.
