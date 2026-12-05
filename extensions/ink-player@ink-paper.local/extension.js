// Ink & Paper — Ink Player: a Now Playing HUD panel on the desktop.
// Listens to MPRIS (Spotify first, then any player) so the cover and title
// change the moment the song does. Covers are inked by
// ~/.local/share/ink-paper/nowplaying.py (cached per song), which also
// fetches synced lyrics from lrclib.net. LRCLIB times whole lines only, so
// the bold "current word" is estimated by spreading each line over its words.

import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const MPRIS_PREFIX = 'org.mpris.MediaPlayer2.';
const MPRIS_PATH = '/org/mpris/MediaPlayer2';
const PLAYER_IFACE = 'org.mpris.MediaPlayer2.Player';
const HELPER = GLib.build_filenamev([GLib.get_home_dir(), '.local/share/ink-paper/nowplaying.py']);
const POS_X = 0.035, POS_Y = 0.52;   // same column as the desktop clock
const COVER = 132;
const CELLS = 18;

function clock(us) {
    const s = Math.max(0, Math.floor(us / 1e6));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

function unpack(v) {
    return v ? v.deepUnpack() : null;
}

export default class InkPlayerExtension extends Extension {
    enable() {
        this._bus = Gio.DBus.session;
        this._players = new Map();    // bus name -> {proxy, sigId}
        this._current = null;
        this._coverUrl = null;
        this._coverCancel = null;
        this._lyrics = null;          // [{t, text, words:[{w, start, end}]}]
        this._lyricsKey = null;
        this._lyricsCancel = null;
        this._pos = 0;                // µs, at this._posAt (monotonic µs)
        this._posAt = GLib.get_monotonic_time();
        this._playing = false;
        this._shownLine = -2;
        this._shownWord = -2;

        this._setPalette();
        St.Settings.get().connectObject('notify::color-scheme', () => {
            // GNOME swaps the stylesheet itself; the lyric colours live here
            this._setPalette();
            this._shownLine = this._shownWord = -2;
        }, this);

        this._buildUi();

        this._nameSub = this._bus.signal_subscribe('org.freedesktop.DBus',
            'org.freedesktop.DBus', 'NameOwnerChanged', '/org/freedesktop/DBus',
            null, Gio.DBusSignalFlags.NONE, (_c, _s, _p, _i, _sig, params) => {
                const [name, , newOwner] = params.deepUnpack();
                if (!name.startsWith(MPRIS_PREFIX))
                    return;
                if (newOwner)
                    this._addPlayer(name);
                else
                    this._removePlayer(name);
            });

        this._bus.call('org.freedesktop.DBus', '/org/freedesktop/DBus',
            'org.freedesktop.DBus', 'ListNames', null, null,
            Gio.DBusCallFlags.NONE, -1, null, (conn, res) => {
                try {
                    const [names] = conn.call_finish(res).deepUnpack();
                    names.filter(n => n.startsWith(MPRIS_PREFIX)).forEach(n => this._addPlayer(n));
                } catch (e) {
                    console.log(`ink-player: ${e}`);
                }
            });

        this._tick = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
            this._updatePosition();
            return GLib.SOURCE_CONTINUE;
        });
        this._fast = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 80, () => {
            this._renderLyrics();
            return GLib.SOURCE_CONTINUE;
        });
    }

    disable() {
        if (this._tick)
            GLib.source_remove(this._tick);
        this._tick = null;
        if (this._fast)
            GLib.source_remove(this._fast);
        this._fast = null;
        this._lyricsCancel?.cancel();
        if (this._nameSub)
            this._bus.signal_unsubscribe(this._nameSub);
        this._nameSub = null;
        this._coverCancel?.cancel();
        for (const name of [...this._players.keys()])
            this._removePlayer(name);
        Main.layoutManager.disconnectObject(this);
        St.Settings.get().disconnectObject(this);
        this._panel?.destroy();
        this._panel = null;
        this._players = null;
        this._current = null;
    }

    _setPalette() {
        const light = Main.getStyleVariant?.() === 'light';
        this._pal = light
            ? {dim: '#7A705F', sung: '#1B1714', now: '#000000', next: '#A39A88'}
            : {dim: '#8C8273', sung: '#E6DECD', now: '#F2ECDF', next: '#6E655A'};
    }

    // ---------- UI ----------------------------------------------------
    _buildUi() {
        this._panel = new St.BoxLayout({
            style_class: 'ink-player',
            orientation: Clutter.Orientation.VERTICAL,
            reactive: true,
            visible: false,
        });
        const label = cls => {
            const l = new St.Label({style_class: cls, x_align: Clutter.ActorAlign.START});
            l.clutter_text.ellipsize = Pango.EllipsizeMode.END;
            return l;
        };
        this._head = label('ink-player-head');
        this._cover = new St.Icon({style_class: 'ink-player-cover', icon_size: COVER,
            x_align: Clutter.ActorAlign.START, y_align: Clutter.ActorAlign.START});

        const row = new St.BoxLayout({style_class: 'ink-player-row'});
        this._lyricsBox = new St.BoxLayout({style_class: 'ink-player-lyrics',
            orientation: Clutter.Orientation.VERTICAL, y_align: Clutter.ActorAlign.CENTER,
            y_expand: true, x_expand: true});
        this._prevLine = label('ink-player-lyric-side');
        this._curLine = new St.Label({style_class: 'ink-player-lyric-current',
            x_align: Clutter.ActorAlign.START});
        this._curLine.clutter_text.line_wrap = true;
        this._curLine.clutter_text.line_wrap_mode = Pango.WrapMode.WORD_CHAR;
        this._curLine.clutter_text.ellipsize = Pango.EllipsizeMode.NONE;
        this._nextLine = label('ink-player-lyric-side');
        for (const side of [this._prevLine, this._nextLine]) {
            try {
                side.add_effect(new Shell.BlurEffect({mode: Shell.BlurMode.ACTOR,
                    radius: 3, brightness: 1.0}));
            } catch (e) {
                console.log(`ink-player: blur: ${e}`);
            }
        }
        this._lyricsBox.add_child(this._prevLine);
        this._lyricsBox.add_child(this._curLine);
        this._lyricsBox.add_child(this._nextLine);
        row.add_child(this._cover);
        row.add_child(this._lyricsBox);
        this._title = label('ink-player-title');
        this._artist = label('ink-player-artist');
        this._bar = label('ink-player-bar');

        const controls = new St.BoxLayout({style_class: 'ink-player-controls'});
        const button = (glyph, method) => {
            const b = new St.Button({style_class: 'ink-player-btn', label: glyph,
                can_focus: true, track_hover: true});
            b.connect('clicked', () => this._send(method));
            controls.add_child(b);
            return b;
        };
        button('⏮', 'Previous');
        this._playBtn = button('⏸', 'PlayPause');
        button('⏭', 'Next');

        for (const a of [this._head, row, this._title, this._artist, this._bar, controls])
            this._panel.add_child(a);

        Main.layoutManager._backgroundGroup.add_child(this._panel);
        this._place();
        Main.layoutManager.connectObject('monitors-changed', () => this._place(), this);
    }

    _place() {
        const m = Main.layoutManager.primaryMonitor;
        if (!m || !this._panel)
            return;
        this._panel.set_position(Math.round(m.x + m.width * POS_X), Math.round(m.y + m.height * POS_Y));
    }

    // ---------- players -------------------------------------------------
    _addPlayer(name) {
        if (!this._players || this._players.has(name))
            return;
        const entry = {proxy: null, sigId: 0};
        this._players.set(name, entry);
        Gio.DBusProxy.new(this._bus, Gio.DBusProxyFlags.GET_INVALIDATED_PROPERTIES, null,
            name, MPRIS_PATH, PLAYER_IFACE, null, (_o, res) => {
                try {
                    const proxy = Gio.DBusProxy.new_finish(res);
                    if (!this._players || this._players.get(name) !== entry)
                        return;
                    entry.proxy = proxy;
                    entry.sigId = proxy.connect('g-properties-changed', () => this._refresh());
                    entry.seekId = proxy.connect('g-signal', (_p, _s, signal) => {
                        if (signal === 'Seeked' && proxy === this._current)
                            this._updatePosition();
                    });
                    this._refresh();
                } catch (e) {
                    console.log(`ink-player: ${name}: ${e}`);
                }
            });
    }

    _removePlayer(name) {
        const entry = this._players?.get(name);
        if (!entry)
            return;
        if (entry.proxy && entry.sigId)
            entry.proxy.disconnect(entry.sigId);
        if (entry.proxy && entry.seekId)
            entry.proxy.disconnect(entry.seekId);
        this._players.delete(name);
        this._refresh();
    }

    _pick() {
        let best = null, bestScore = -1;
        for (const [name, {proxy}] of this._players) {
            if (!proxy)
                continue;
            const status = unpack(proxy.get_cached_property('PlaybackStatus'));
            const meta = unpack(proxy.get_cached_property('Metadata'));
            if (!meta || status === 'Stopped' || !status)
                continue;
            const score = (status === 'Playing' ? 2 : 0) + (name.includes('.spotify') ? 1 : 0);
            if (score > bestScore) {
                best = proxy;
                bestScore = score;
            }
        }
        return best;
    }

    _refresh() {
        if (!this._panel)
            return;
        const p = this._pick();
        this._current = p;
        if (!p) {
            this._panel.hide();
            return;
        }
        const status = unpack(p.get_cached_property('PlaybackStatus'));
        const meta = unpack(p.get_cached_property('Metadata')) ?? {};
        const playing = status === 'Playing';
        const title = unpack(meta['xesam:title']) || '—';
        const artists = unpack(meta['xesam:artist']);
        const artist = (Array.isArray(artists) ? artists.join(', ') : artists) ||
            unpack(meta['xesam:album']) || '';

        this._head.text = playing ? '// NOW PLAYING' : '// PAUSED';
        this._title.text = title;
        this._artist.text = artist.toUpperCase();
        this._playBtn.label = playing ? '⏸' : '▶';
        this._length = Number(unpack(meta['mpris:length']) ?? 0);
        this._setCover(unpack(meta['mpris:artUrl']) || '');
        this._setLyrics(artist, title, unpack(meta['xesam:album']) || '');
        if (playing !== this._playing) {
            this._pos = this._estimate();
            this._posAt = GLib.get_monotonic_time();
            this._playing = playing;
        }
        this._panel.show();
        this._updatePosition();
    }

    _setCover(url) {
        if (url === this._coverUrl)
            return;
        this._coverUrl = url;
        this._coverCancel?.cancel();
        const cancel = new Gio.Cancellable();
        this._coverCancel = cancel;
        try {
            const proc = Gio.Subprocess.new(['/usr/bin/python3', '-I', HELPER, 'cover', url],
                Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
            proc.communicate_utf8_async(null, cancel, (pr, res) => {
                try {
                    const [, out] = pr.communicate_utf8_finish(res);
                    const path = out.trim();
                    if (path && this._cover && this._coverUrl === url)
                        this._cover.gicon = new Gio.FileIcon({file: Gio.File.new_for_path(path)});
                } catch (e) {
                    if (!e.matches?.(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                        console.log(`ink-player: cover: ${e}`);
                }
            });
        } catch (e) {
            console.log(`ink-player: cover: ${e}`);
        }
    }

    _updatePosition() {
        const p = this._current;
        if (!p || !this._panel?.visible)
            return;
        this._bus.call(p.g_name, MPRIS_PATH, 'org.freedesktop.DBus.Properties', 'Get',
            new GLib.Variant('(ss)', [PLAYER_IFACE, 'Position']), null,
            Gio.DBusCallFlags.NONE, 500, null, (conn, res) => {
                let pos = 0;
                try {
                    pos = Number(conn.call_finish(res).deepUnpack()[0].deepUnpack());
                } catch {
                    pos = 0;
                }
                if (!this._bar)
                    return;
                this._pos = pos;
                this._posAt = GLib.get_monotonic_time();
                const len = this._length || 0;
                const filled = len ? Math.min(CELLS, Math.round(CELLS * pos / len)) : 0;
                this._bar.text = `[${'█'.repeat(filled)}${'░'.repeat(CELLS - filled)}] ${clock(pos)}/${clock(len)}`;
            });
    }

    // ---------- lyrics ------------------------------------------------
    _estimate() {
        if (!this._playing)
            return this._pos;
        return this._pos + (GLib.get_monotonic_time() - this._posAt);
    }

    _setLyrics(artist, title, album) {
        const key = `${artist}|${title}`;
        if (key === this._lyricsKey)
            return;
        this._lyricsKey = key;
        this._lyrics = null;
        this._shownLine = this._shownWord = -2;
        this._showLines('', '// SEARCHING LYRICS', '', true);
        this._lyricsCancel?.cancel();
        const cancel = new Gio.Cancellable();
        this._lyricsCancel = cancel;
        const secs = String(Math.round((this._length || 0) / 1e6));
        try {
            const proc = Gio.Subprocess.new(['/usr/bin/python3', '-I', HELPER, 'lyrics',
                artist, title, album, secs],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
            proc.communicate_utf8_async(null, cancel, (pr, res) => {
                try {
                    const [, out] = pr.communicate_utf8_finish(res);
                    if (this._lyricsKey !== key || !this._curLine)
                        return;
                    const data = JSON.parse(out || '{}');
                    this._lyrics = this._prepare(data.lines || []);
                    if (!this._lyrics.length) {
                        const msg = data.instrumental ? '// INSTRUMENTAL'
                            : data.error ? '// LYRICS OFFLINE' : '// NO SYNCED LYRICS';
                        this._showLines('', msg, '', true);
                    }
                    this._shownLine = this._shownWord = -2;
                } catch (e) {
                    if (!e.matches?.(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                        console.log(`ink-player: lyrics: ${e}`);
                }
            });
        } catch (e) {
            console.log(`ink-player: lyrics: ${e}`);
        }
    }

    // Spread each line's time over its words by length (LRCLIB has no word timing).
    // Word timing: real per-word times when the lyrics carry them (enhanced
    // LRC); otherwise estimated from syllables, since LRCLIB only times lines.
    _prepare(lines) {
        const syllables = w => {
            const v = w.toLowerCase().replace(/[^a-zÀ-ɏ]/g, '')
                .replace(/(?:[^laeiouy]es|ed|[^laeiouy]e)$/, '').replace(/^y/, '')
                .match(/[aeiouyÀ-ɏ]{1,2}/g);
            return Math.max(1, v ? v.length : Math.ceil(w.length / 3));
        };
        const out = lines.map(([t, text, timed]) => ({t: t * 1000, text, timed}));
        out.forEach((line, i) => {
            const next = i + 1 < out.length ? out[i + 1].t : line.t + 6e6;
            if (Array.isArray(line.timed) && line.timed.length) {
                // real timing; words sharing one timestamp are spread to the next one
                const ws = line.timed.map(([ms, w]) => ({w, start: ms * 1000}));
                for (let k = 0; k < ws.length;) {
                    let j = k;
                    while (j + 1 < ws.length && ws[j + 1].start === ws[k].start)
                        j++;
                    const until = j + 1 < ws.length ? ws[j + 1].start
                        : Math.min(next, ws[k].start + 700e3 * (j - k + 1));
                    const step = (until - ws[k].start) / (j - k + 1);
                    for (let m = k; m <= j; m++) {
                        ws[m].start = ws[k].start + step * (m - k);
                        ws[m].end = ws[m].start + step;
                    }
                    k = j + 1;
                }
                line.words = ws;
                return;
            }
            const words = line.text.split(/\s+/).filter(Boolean);
            // weight = syllables, plus a breath after commas and other pauses
            const weight = words.map(w => syllables(w) + (/[,;:—-]$/.test(w) ? 0.8 : 0));
            const total = weight.reduce((a, b) => a + b, 0) || 1;
            // ~4.5 syllables a second is typical singing; a longer gap is a pause
            const span = Math.min((next - line.t) * 0.94, total * 220e3 + 250e3);
            let at = line.t;
            line.words = words.map((w, k) => {
                const d = span * weight[k] / total;
                const word = {w, start: at, end: at + d};
                at += d;
                return word;
            });
        });
        return out;
    }

    _showLines(prev, cur, next, isMarkupPlain = false) {
        this._prevLine.text = prev;
        this._nextLine.text = next;
        if (isMarkupPlain)
            this._curLine.clutter_text.set_markup(
                `<span foreground="${this._pal.dim}">${GLib.markup_escape_text(cur, -1)}</span>`);
        else
            this._curLine.clutter_text.set_markup(cur);
    }

    _renderLyrics() {
        const L = this._lyrics;
        if (!L || !L.length || !this._panel?.visible)
            return;
        const now = this._estimate() + 80e3;
        let i = -1;
        for (let k = 0; k < L.length && L[k].t <= now; k++)
            i = k;
        const words = i >= 0 ? L[i].words : [];
        let w = -1;
        for (let k = 0; k < words.length && words[k].start <= now; k++)
            w = k;
        if (i === this._shownLine && w === this._shownWord)
            return;
        const lineChanged = i !== this._shownLine;
        this._shownLine = i;
        this._shownWord = w;

        const esc = t => GLib.markup_escape_text(t, -1);
        let cur;
        if (i < 0) {
            cur = `<span foreground="${this._pal.dim}">· · ·</span>`;
        } else if (!words.length) {
            cur = `<span foreground="${this._pal.dim}">♪</span>`;
        } else {
            const doneWord = w >= 0 && now > words[w].end;
            cur = words.map((x, k) => {
                if (k < w || (k === w && doneWord))
                    return `<span foreground="${this._pal.sung}">${esc(x.w)}</span>`;
                if (k === w)
                    return `<span foreground="${this._pal.now}" weight="bold">${esc(x.w)}</span>`;
                return `<span foreground="${this._pal.next}">${esc(x.w)}</span>`;
            }).join(' ');
        }
        const prev = i > 0 ? L[i - 1].text : '';
        const next = i + 1 < L.length ? L[i + 1].text : '';
        this._showLines(prev, cur, next);

        if (lineChanged) {
            this._curLine.remove_all_transitions();
            this._curLine.opacity = 0;
            this._curLine.translation_y = 6;
            this._curLine.ease({opacity: 255, translation_y: 0, duration: 180,
                mode: Clutter.AnimationMode.EASE_OUT_QUAD});
        }
    }

    _send(method) {
        this._current?.call(method, null, Gio.DBusCallFlags.NONE, -1, null, null);
    }
}
