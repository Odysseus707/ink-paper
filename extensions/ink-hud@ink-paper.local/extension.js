// Ink & Paper — Ink HUD: NieR-style "target lock" on the focused window.
// Four paper corner brackets just outside the window and an info strip hanging
// under its bottom edge. Drawn by GNOME Shell, so it works for every app.
// Also: when focus moves, the brackets fly from the old window to the new one
// and lock on (like a reticle changing targets), and switching
// workspaces flashes a big zine-style page number.

import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const GAP = 6;        // brackets sit this far outside the window
const LEN = 18;       // bracket arm length
const THICK = 2;      // bracket thickness
const STRIP_GAP = 6;  // space between window bottom and the strip
const STRIP_H = 20;

function readRamPercent() {
    try {
        const [ok, bytes] = GLib.file_get_contents('/proc/meminfo');
        if (!ok)
            return null;
        const text = new TextDecoder().decode(bytes);
        const total = Number(/MemTotal:\s+(\d+)/.exec(text)?.[1]);
        const avail = Number(/MemAvailable:\s+(\d+)/.exec(text)?.[1]);
        return total ? Math.round(100 * (total - avail) / total) : null;
    } catch {
        return null;
    }
}

export default class InkHudExtension extends Extension {
    enable() {
        this._win = null;
        this._winSignals = [];

        this._root = new St.Widget({reactive: false, visible: false});
        this._brackets = [];
        for (let i = 0; i < 4; i++) {
            const h = new St.Widget({style_class: 'ink-hud-bar', width: LEN, height: THICK});
            const v = new St.Widget({style_class: 'ink-hud-bar', width: THICK, height: LEN});
            this._root.add_child(h);
            this._root.add_child(v);
            this._brackets.push([h, v]);
        }

        this._strip = new St.BoxLayout({style_class: 'ink-hud-strip', height: STRIP_H});
        this._left = new St.Label({style_class: 'ink-hud-strip-text',
            y_align: Clutter.ActorAlign.CENTER});
        this._right = new St.Label({style_class: 'ink-hud-strip-text ink-hud-strip-dim',
            y_align: Clutter.ActorAlign.CENTER, x_expand: true, x_align: Clutter.ActorAlign.END});
        this._strip.add_child(this._left);
        this._strip.add_child(this._right);
        this._root.add_child(this._strip);

        global.window_group.add_child(this._root);

        // workspace stamp
        this._stamp = new St.BoxLayout({style_class: 'ink-hud-stamp',
            orientation: Clutter.Orientation.VERTICAL, visible: false, reactive: false});
        this._stampNum = new St.Label({style_class: 'ink-hud-stamp-num',
            x_align: Clutter.ActorAlign.CENTER});
        this._stampLabel = new St.Label({style_class: 'ink-hud-stamp-label', text: '// WORKSPACE',
            x_align: Clutter.ActorAlign.CENTER});
        this._stamp.add_child(this._stampNum);
        this._stamp.add_child(this._stampLabel);
        Main.layoutManager.uiGroup.add_child(this._stamp);

        global.display.connectObject(
            'notify::focus-window', () => this._track(global.display.focus_window, true),
            'restacked', () => this._restack(),
            this);
        Main.overview.connectObject(
            'showing', () => this._root.hide(),
            'hidden', () => this._update(),
            this);
        global.window_manager.connectObject(
            'switch-workspace', (_wm, _from, to) => {
                this._update();
                this._showStamp(to);
            }, this);

        // Light/dark: GNOME swaps our stylesheets itself; `ink-paper sync-mode`
        // switches the rest (shell theme, icons, clock, dock, GTK3, music pill).
        St.Settings.get().connectObject('notify::color-scheme', () => {
            if (this._syncId)
                GLib.source_remove(this._syncId);
            this._syncId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 300, () => {
                this._syncId = null;
                const cli = GLib.build_filenamev([GLib.get_home_dir(), '.local/bin/ink-paper']);
                if (GLib.file_test(cli, GLib.FileTest.EXISTS)) {
                    try {
                        Gio.Subprocess.new([cli, 'sync-mode'], Gio.SubprocessFlags.NONE);
                    } catch (e) {
                        console.log(`ink-hud: sync-mode: ${e}`);
                    }
                }
                return GLib.SOURCE_REMOVE;
            });
        }, this);

        this._tick = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 2, () => {
            this._updateText();
            return GLib.SOURCE_CONTINUE;
        });

        // click spark: four tiny brackets snap shut where you click.
        // An input filter sees clicks everywhere (shell UI and app windows) and never blocks them.
        this._sparks = new Set();
        this._sparkFilter = Clutter.Event.add_filter(global.stage, event => {
            if (event.type() === Clutter.EventType.BUTTON_PRESS &&
                event.get_button() === Clutter.BUTTON_PRIMARY) {
                const [x, y] = event.get_coords();
                this._spark(x, y);
            }
            return Clutter.EVENT_PROPAGATE;
        });

        this._track(global.display.focus_window, true);
    }

    _spark(x, y) {
        if (this._sparks.size >= 6)
            return;
        const SIZE = 18, L = 6, T = 2, FROM = 10;
        const root = new St.Widget({reactive: false, x: Math.round(x - SIZE / 2),
            y: Math.round(y - SIZE / 2), width: SIZE, height: SIZE});
        Main.layoutManager.uiGroup.add_child(root);
        this._sparks.add(root);
        for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
            const corner = new St.Widget({reactive: false,
                x: sx < 0 ? 0 : SIZE - L, y: sy < 0 ? 0 : SIZE - L, width: L, height: L});
            corner.add_child(new St.Widget({style_class: 'ink-hud-spark',
                x: 0, y: sy < 0 ? 0 : L - T, width: L, height: T}));
            corner.add_child(new St.Widget({style_class: 'ink-hud-spark',
                x: sx < 0 ? 0 : L - T, y: 0, width: T, height: L}));
            corner.translation_x = sx * FROM;
            corner.translation_y = sy * FROM;
            root.add_child(corner);
            corner.ease({translation_x: 0, translation_y: 0, duration: 260,
                mode: Clutter.AnimationMode.EASE_OUT_EXPO});
        }
        root.ease({opacity: 0, delay: 200, duration: 220,
            mode: Clutter.AnimationMode.EASE_IN_QUAD,
            onStopped: () => {
                this._sparks?.delete(root);
                root.destroy();
            }});
    }

    disable() {
        if (this._sparkFilter)
            Clutter.Event.remove_filter(this._sparkFilter);
        this._sparkFilter = null;
        for (const s of this._sparks ?? [])
            s.destroy();
        this._sparks = null;
        if (this._tick)
            GLib.source_remove(this._tick);
        this._tick = null;
        if (this._syncId)
            GLib.source_remove(this._syncId);
        this._syncId = null;
        St.Settings.get().disconnectObject(this);
        this._untrack();
        global.display.disconnectObject(this);
        Main.overview.disconnectObject(this);
        global.window_manager.disconnectObject(this);
        this._root?.destroy();
        this._root = null;
        this._stamp?.destroy();
        this._stamp = null;
        this._brackets = null;
    }

    _untrack() {
        if (this._win)
            for (const id of this._winSignals)
                this._win.disconnect(id);
        this._winSignals = [];
        this._win = null;
    }

    _track(win, animate) {
        this._untrack();
        if (!win || win.get_window_type() !== Meta.WindowType.NORMAL || win.skip_taskbar) {
            this._root.hide();
            return;
        }
        this._win = win;
        const upd = () => this._update();
        for (const sig of ['position-changed', 'size-changed', 'notify::minimized',
            'notify::fullscreen', 'notify::maximized-horizontally', 'notify::maximized-vertically',
            'workspace-changed', 'notify::title'])
            this._winSignals.push(win.connect(sig, upd));
        this._winSignals.push(win.connect('unmanaged', () => {
            this._untrack();
            this._root.hide();
        }));
        this._update(animate);
    }

    _restack() {
        const actor = this._win?.get_compositor_private();
        if (actor && actor.get_parent() === global.window_group)
            global.window_group.set_child_above_sibling(this._root, actor);
    }

    _update(animate = false) {
        const w = this._win;
        if (!this._root)
            return;
        const hide = !w || Main.overview.visible || w.minimized || w.fullscreen ||
            w.get_maximize_flags?.() === Meta.MaximizeFlags.BOTH ||
            (w.maximized_horizontally && w.maximized_vertically) ||
            w.get_workspace() !== global.workspace_manager.get_active_workspace();
        if (hide) {
            this._root.hide();
            return;
        }
        // where each bracket bar is right now, to fly from there on a retarget
        const retarget = animate && this._root.visible && this._root.opacity > 0;
        const oldAbs = retarget ? this._brackets.flat().map(b =>
            [this._root.x + b.x + b.translation_x, this._root.y + b.y + b.translation_y]) : null;

        const r = w.get_frame_rect();
        const x0 = r.x - GAP, y0 = r.y - GAP;
        const W = r.width + 2 * GAP, H = r.height + 2 * GAP;
        this._root.set_position(x0, y0);
        this._root.set_size(W, H + STRIP_GAP + STRIP_H);

        const corners = [[0, 0, 1, 1], [W, 0, -1, 1], [0, H, 1, -1], [W, H, -1, -1]];
        corners.forEach(([cx, cy, sx, sy], i) => {
            const [h, v] = this._brackets[i];
            h.set_position(sx > 0 ? cx : cx - LEN, sy > 0 ? cy : cy - THICK);
            v.set_position(sx > 0 ? cx : cx - THICK, sy > 0 ? cy : cy - LEN);
        });

        // strip under the window, only if it fits on screen
        const mon = global.display.get_monitor_geometry(w.get_monitor());
        const stripY = r.y + r.height + STRIP_GAP;
        const fits = stripY + STRIP_H <= mon.y + mon.height - 2;
        this._strip.visible = fits;
        this._strip.set_position(GAP, H - GAP + STRIP_GAP);
        this._strip.set_size(r.width, STRIP_H);
        this._updateText();

        this._restack();
        if (retarget) {
            this._lockOn(oldAbs, x0, y0);
        } else if (!this._root.visible || animate) {
            this._root.show();
            this._root.remove_all_transitions();
            this._root.opacity = 0;
            this._root.set_pivot_point(0.5, 0.5);
            this._root.scale_x = this._root.scale_y = 1.03;
            this._root.ease({opacity: 255, scale_x: 1, scale_y: 1, duration: 160,
                mode: Clutter.AnimationMode.EASE_OUT_QUAD});
        }
    }

    // Brackets keep their old screen spots, then glide onto the new window;
    // the info strip fades in once they've locked on.
    _lockOn(oldAbs, x0, y0) {
        this._root.remove_all_transitions();
        this._root.opacity = 255;
        this._root.scale_x = this._root.scale_y = 1;
        this._brackets.flat().forEach((b, i) => {
            b.remove_all_transitions();
            b.translation_x = oldAbs[i][0] - (x0 + b.x);
            b.translation_y = oldAbs[i][1] - (y0 + b.y);
            b.ease({translation_x: 0, translation_y: 0, duration: 300,
                mode: Clutter.AnimationMode.EASE_OUT_EXPO});
        });
        this._strip.remove_all_transitions();
        this._strip.opacity = 0;
        this._strip.ease({opacity: 255, delay: 200, duration: 160,
            mode: Clutter.AnimationMode.EASE_OUT_QUAD});
    }

    _showStamp(index) {
        const st = this._stamp;
        if (!st)
            return;
        const mon = Main.layoutManager.primaryMonitor;
        this._stampNum.text = String(index + 1).padStart(2, '0');
        st.remove_all_transitions();
        st.show();
        const [, natW] = st.get_preferred_width(-1);
        const [, natH] = st.get_preferred_height(natW);
        st.set_position(Math.round(mon.x + (mon.width - natW) / 2),
            Math.round(mon.y + (mon.height - natH) / 2));
        st.opacity = 0;
        st.translation_y = 12;
        st.ease({opacity: 255, translation_y: 0, duration: 140,
            mode: Clutter.AnimationMode.EASE_OUT_QUAD,
            onComplete: () => {
                st.ease({opacity: 0, delay: 480, duration: 260,
                    mode: Clutter.AnimationMode.EASE_IN_QUAD,
                    onComplete: () => st.hide()});
            }});
    }

    _updateText() {
        const w = this._win;
        if (!w || !this._strip?.visible)
            return;
        const app = Shell.WindowTracker.get_default().get_window_app(w);
        const name = (app?.get_name() || w.get_wm_class() || 'WINDOW').toUpperCase();
        const r = w.get_frame_rect();
        const ws = (w.get_workspace()?.index() ?? 0) + 1;
        const ram = readRamPercent();
        const now = GLib.DateTime.new_now_local().format('%H:%M');
        this._left.text = `-- ${name} --`;
        this._right.text = `${r.width}×${r.height}   WS ${ws}` +
            (ram !== null ? `   RAM ${ram}%` : '') + `   ${now}`;
    }
}
