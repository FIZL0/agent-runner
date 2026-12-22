"""F821 (concept K55, option C): the tray icon. `agent-runner tray` puts an icon in the desktop's tray (a
StatusNotifierItem on Linux: KDE, GNOME with its AppIndicator extension, Waybar's tray): its colour says how the run
is (green running, amber something needs you, grey paused or no run), its tooltip says what runs; a left click opens
the mini run page (the run page at ?mini=1: running tasks, Needs you with its answer buttons, Pause / Slots / Stop /
New chat, Run page) in a small window, a second click closes it; a right click opens a plain menu.
`agent-runner tray --waybar` is a Waybar custom module instead: one JSON line every few seconds with a short count
(`3▶ 2!`), and `agent-runner tray --popup` opens the mini run page (the module's on-click).

It reads the same snapshot the run page draws (GET /snapshot) and acts through the same /act, so it counts nothing
of its own. On Windows the notification area's icon is agent_runner/tray_windows.py (F822)."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess as sp
import sys
import time
import urllib.request
from urllib.parse import urlsplit, urlunsplit

POLL = 4.0  # seconds between looks at the run
ITEM_PATH, MENU_PATH = '/StatusNotifierItem', '/MenuBar'
SNI = 'org.kde.StatusNotifierItem'
MENU = 'com.canonical.dbusmenu'
PROPS = 'org.freedesktop.DBus.Properties'
TINTS = {'needs': (229, 181, 74), 'running': (76, 195, 138), 'paused': (139, 146, 156), 'off': (90, 96, 104)}
BROWSERS = ('chromium', 'chromium-browser', 'google-chrome-stable', 'google-chrome', 'brave', 'brave-browser',
            'microsoft-edge-stable', 'microsoft-edge')
POPUP_SIZE = (380, 560)


# ---- what the run is doing, in a few words -------------------------------------------------------------------

def page_url(notes_file=None) -> str:
    """The run page's own address with its key ('' while no run serves it): the loopback one when there is one."""
    try:
        if notes_file is None:
            from agent_runner.config import cfg
            notes_file = cfg().notes('web.url')
        urls = notes_file.read_text(encoding='utf-8').split()
    except (OSError, SystemExit, Exception):  # noqa: BLE001 - no project, no run: no page
        return ''
    local = [u for u in urls if urlsplit(u).hostname in ('127.0.0.1', 'localhost')]
    return (local or urls or [''])[0]


def with_path(url: str, path: str, extra: str = '') -> str:
    """`url` (the page, with ?t=KEY) at `path`, its key kept, `extra` ('mini=1') added to the query."""
    p = urlsplit(url)
    q = '&'.join(x for x in (p.query, extra) if x)
    return urlunsplit((p.scheme, p.netloc, path, q, ''))


def mini_url(url: str) -> str:
    return with_path(url, '/', 'mini=1') if url else ''


def snapshot(url: str, timeout: float = 5.0) -> dict:
    """The run page's snapshot, {} when no run answers."""
    if not url:
        return {}
    try:
        with urllib.request.urlopen(with_path(url, '/snapshot'), timeout=timeout) as r:
            snap = json.loads(r.read().decode('utf-8'))
    except (OSError, ValueError):
        return {}
    return {} if not isinstance(snap, dict) or snap.get('error') else snap


def act(url: str, name: str, args: dict, timeout: float = 30.0) -> dict:
    """One action through the run page's /act, as its buttons send it."""
    if not url:
        return {'ok': False, 'out': 'no run is up'}
    req = urllib.request.Request(with_path(url, '/act'), data=json.dumps({'name': name, 'args': args}).encode(),
                                 headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode('utf-8'))
    except (OSError, ValueError) as e:
        return {'ok': False, 'out': str(e)}


def running(snap: dict) -> list[dict]:
    """The slots on a task: [{'task', 'title', 'when'}]."""
    out = []
    for s in snap.get('sessions') or []:
        if s.get('task') and s.get('state') != 'idle':
            m = s.get('minutes')
            out.append({'task': s['task'], 'title': s.get('title') or '',
                        'when': (f'{m}m' if m is not None else '') if s.get('state') == 'running' else str(s.get('state') or '')})
    return out


def look(snap: dict) -> dict:
    """What the icon shows: state (needs, running, paused, off), counts, the short text and the tooltip lines."""
    if not snap:
        return {'state': 'off', 'running': 0, 'needs': 0, 'slots': 0, 'text': '–', 'title': 'agent-runner: no run is up',
                'lines': ['No run is up here.'], 'project': ''}
    run = snap.get('run') or {}
    rows, needs = running(snap), len(snap.get('needs') or [])
    state = 'needs' if needs else 'paused' if run.get('paused') else 'running'
    project = snap.get('project') or 'agent-runner'
    title = f"{project}: {run.get('state') or 'Running'}" + (f" · {run['say']}" if run.get('say') else '')
    lines = [f"{r['task']} {r['title']}".strip() + (f" ({r['when']})" if r['when'] else '') for r in rows] or ['No task is running']
    if needs:
        lines.append(f'{needs} need{"s" if needs == 1 else ""} you')
    text = f'{len(rows)}▶' + (f' {needs}!' if needs else '') + (' ⏸' if run.get('paused') else '')
    return {'state': state, 'running': len(rows), 'needs': needs, 'slots': snap.get('slots') or 0, 'text': text,
            'title': title, 'lines': lines, 'project': project, 'paused': bool(run.get('paused')),
            'stopping': bool(run.get('stopping'))}


def waybar_line(lk: dict) -> str:
    """One line of Waybar's custom module (return-type json)."""
    return json.dumps({'text': lk['text'], 'alt': lk['state'], 'class': lk['state'],
                       'tooltip': '\n'.join([lk['title'], *lk['lines']])}, ensure_ascii=False)


# ---- the icon ------------------------------------------------------------------------------------------------

def pixmap(size: int, tint: tuple[int, int, int]) -> bytes:
    """F835: the app's loop icon (docs/img/icon/loop.svg): an open ring with a dot, in `tint`, as ARGB32 in network
    byte order. The ring's gap runs from 215 to 290 degrees (clockwise from the right), as in the SVG."""
    import math
    out = bytearray()
    c, r_out, r_in, r_dot = (size - 1) / 2, size * 13 / 32, size * 9 / 32, size * 4 / 32
    for y in range(size):
        for x in range(size):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            ang = math.degrees(math.atan2(y - c, x - c)) % 360
            on = d <= r_dot or (r_in <= d <= r_out and not 215 <= ang <= 290)
            edge = min(abs(d - r_dot), abs(d - r_in), abs(d - r_out))
            a = 255 if on and edge > 0.5 else 150 if on or edge < 0.5 else 0
            out += bytes((a, *tint)) if a else b'\0\0\0\0'
    return bytes(out)


# ---- the popup -----------------------------------------------------------------------------------------------

def popup_argv(url: str, env=os.environ, which=shutil.which, data_dir: str = '') -> list[str]:
    """How to open the mini run page in a small window of its own: a Chromium-family browser as an app window (its own
    profile, so it is a process of its own the tray can close); on Hyprland through `hyprctl dispatch exec` with float,
    size and a place under the bar; else the default browser (`[]`: webbrowser)."""
    exe = next((b for b in BROWSERS if which(b)), '')
    if not exe:
        return []
    w, h = POPUP_SIZE
    argv = [exe, f'--app={url}', f'--window-size={w},{h}', '--class=agent-runner-mini', '--no-first-run',
            '--no-default-browser-check'] + ([f'--user-data-dir={data_dir}'] if data_dir else [])
    if env.get('HYPRLAND_INSTANCE_SIGNATURE') and which('hyprctl'):
        import shlex
        return ['hyprctl', 'dispatch', 'exec', f'[float;size {w} {h};move 100%-{w + 12} 44] ' + shlex.join(argv)]
    return argv


class Popup:
    """The mini run page's window: a click opens it, the next one closes it."""

    def __init__(self, data_dir: str = ''):
        self.proc, self.data_dir, self.pid = None, data_dir, 0

    def toggle(self, url: str) -> str:
        if self.close():
            return 'closed'
        return self.open(url)

    def close(self) -> bool:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.proc = None
            return True
        if self.pid and _alive(self.pid, self.data_dir):
            os.kill(self.pid, 15)
            self.pid = 0
            return True
        return False

    def open(self, url: str) -> str:
        if not url:
            return 'no run is up'
        argv = popup_argv(url, data_dir=self.data_dir)
        if not argv:
            import webbrowser
            webbrowser.open(url)
            return 'opened in the browser'
        if argv[0] == 'hyprctl':  # Hyprland starts it: find its pid by the profile folder's lock afterwards
            sp.run(argv, stdout=sp.DEVNULL, stderr=sp.DEVNULL, check=False)
            self.pid = _profile_pid(self.data_dir)
            return 'opened'
        self.proc = sp.Popen(argv, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        return 'opened'


def _alive(pid: int, data_dir: str = '') -> bool:
    """`pid` lives (and, given `data_dir`, is the browser on that profile: a stale lock's pid reused is not ours)."""
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    if not data_dir:
        return True
    try:
        with open(f'/proc/{pid}/cmdline', 'rb') as f:
            return data_dir.encode() in f.read()
    except OSError:
        return False


def _profile_pid(data_dir: str, wait: float = 3.0) -> int:
    """The pid of the browser holding `data_dir` (Chromium's SingletonLock link says host-pid)."""
    end = time.monotonic() + wait
    while data_dir:
        try:
            return int(os.readlink(os.path.join(data_dir, 'SingletonLock')).rsplit('-', 1)[1])
        except (OSError, ValueError, IndexError):
            if time.monotonic() >= end:
                return 0
            time.sleep(0.2)
    return 0


# ---- the StatusNotifierItem and its menu ---------------------------------------------------------------------

def menu_items(lk: dict) -> list[tuple[int, str, bool]]:
    """The right-click menu: (id, label, enabled); id 0 a separator. Ids say what a click does (`menu_do`)."""
    items = [(1, lk['title'], False), (0, '', False)]
    items += [(100 + i, line, False) for i, line in enumerate(lk['lines'][:8])]
    items += [(0, '', False), (2, 'Open the mini run page', True), (3, 'Open the run page', True), (0, '', False)]
    if lk['state'] != 'off':
        items += [(4, 'Go on' if lk.get('paused') else 'Pause', True), (5, 'Slot +1', True), (6, 'Slot -1', True),
                  (7, 'New chat', True), (8, 'Stop (running tasks finish)', True), (0, '', False)]
    items.append((9, 'Quit the tray icon', True))
    return items


def menu_do(item: int, lk: dict) -> tuple[str, dict] | str | None:
    """What a menu click does: ('act', name, args) as (name, args), 'mini', 'page', 'quit', or None."""
    return {2: 'mini', 3: 'page', 9: 'quit',
            4: ('run_control', {'key': 'go_on' if lk.get('paused') else 'pause'}),
            5: ('run_control', {'key': 'slot_add'}), 6: ('run_control', {'key': 'slot_remove'}),
            7: ('new_control', {'ask': '', 'wait': False}),
            8: ('run_control', {'key': 'stop', 'confirm': True})}.get(item)  # the menu's own entry is the deliberate press


def layout(items: list[tuple[int, str, bool]], rev: int) -> tuple:
    """dbusmenu's GetLayout answer: (revision, (0, root props, [children as variants]))."""
    kids = []
    for i, label, on in items:
        props = {'type': ('s', 'separator')} if i == 0 else {'label': ('s', label.replace('_', '__')), 'enabled': ('b', on)}
        kids.append(('(ia{sv}av)', (i if i else 1000 + len(kids), props, [])))
    return rev, (0, {'children-display': ('s', 'submenu')}, kids)


class Tray:
    """The icon on the bus: answers the host's calls, and shows the run's look as it changes."""

    def __init__(self, bus_factory=None, url_of=page_url, snap_of=snapshot, act_of=act, popup: Popup | None = None):
        from agent_runner import dbus_wire
        self.url_of, self.snap_of, self.act_of = url_of, snap_of, act_of
        self.lk, self.rev, self.done = look({}), 1, False
        self.popup = popup or Popup()
        self.bus = (bus_factory or dbus_wire.Bus)(self.handle)
        self.name = f'org.kde.StatusNotifierItem-{os.getpid()}-1'
        self.bus.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'RequestName', 'su',
                      (self.name, 4))

    def register(self) -> None:
        self.bus.call('org.kde.StatusNotifierWatcher', '/StatusNotifierWatcher', 'org.kde.StatusNotifierWatcher',
                      'RegisterStatusNotifierItem', 's', (self.name,))

    def props(self) -> dict:
        tint = TINTS[self.lk['state']]
        icon = [(s, s, pixmap(s, tint)) for s in (22, 44)]
        return {'Category': ('s', 'ApplicationStatus'), 'Id': ('s', 'agent-runner'), 'Title': ('s', self.lk['title']),
                'Status': ('s', 'NeedsAttention' if self.lk['state'] == 'needs' else 'Active'),
                'WindowId': ('i', 0), 'IconName': ('s', ''), 'IconPixmap': ('a(iiay)', icon),
                'AttentionIconName': ('s', ''), 'AttentionIconPixmap': ('a(iiay)', icon),
                'OverlayIconName': ('s', ''), 'OverlayIconPixmap': ('a(iiay)', []),
                'ToolTip': ('(sa(iiay)ss)', ('', [], self.lk['title'], '\n'.join(self.lk['lines']))),
                'ItemIsMenu': ('b', False), 'Menu': ('o', MENU_PATH)}

    def menu_props(self) -> dict:
        return {'Version': ('u', 3), 'TextDirection': ('s', 'ltr'), 'Status': ('s', 'normal'), 'IconThemePath': ('as', [])}

    def handle(self, m: dict) -> tuple[str, tuple]:
        iface, member, body = m.get('interface'), m.get('member'), m.get('body') or []
        on_menu = m.get('path') == MENU_PATH
        if iface == PROPS:
            have = self.menu_props() if on_menu else self.props()
            if member == 'GetAll':
                return 'a{sv}', (have,)
            if member == 'Get' and body[1] in have:
                return 'v', (have[body[1]],)
            raise LookupError(member)
        if iface == 'org.freedesktop.DBus.Introspectable' and member == 'Introspect':
            return 's', (f'<node><interface name="{MENU if on_menu else SNI}"/></node>',)
        if iface == SNI or (iface is None and not on_menu):
            if member == 'Activate':  # a left click; a middle click (SecondaryActivate) does nothing
                self.do('mini')
                return '', ()
            if member in ('SecondaryActivate', 'ContextMenu', 'Scroll'):
                return '', ()
        if on_menu:
            if member == 'GetLayout':
                return 'u(ia{sv}av)', layout(menu_items(self.lk), self.rev)
            if member == 'GetGroupProperties':
                return 'a(ia{sv})', ([],)
            if member == 'AboutToShow':
                return 'b', (False,)
            if member == 'AboutToShowGroup':
                return 'aiai', ([], [])
            if member == 'Event':
                if body and body[1] == 'clicked':
                    self.do(menu_do(body[0], self.lk))
                return '', ()
            if member == 'EventGroup':
                for ev in body[0] if body else []:
                    if ev[1] == 'clicked':
                        self.do(menu_do(ev[0], self.lk))
                return 'ai', ([],)
        raise LookupError(member)

    def do(self, what) -> None:
        url = self.url_of()
        if what == 'mini':
            self.popup.toggle(mini_url(url))
        elif what == 'page':
            if url:
                import webbrowser
                webbrowser.open(url)
        elif what == 'quit':
            self.done = True
        elif isinstance(what, tuple):
            self.act_of(url, *what)
            self.refresh()

    def refresh(self) -> None:
        lk = look(self.snap_of(self.url_of()))
        if lk == self.lk:
            return
        old, self.lk, self.rev = self.lk, lk, self.rev + 1
        if old['state'] != lk['state']:
            self.bus.signal(ITEM_PATH, SNI, 'NewIcon')
            self.bus.signal(ITEM_PATH, SNI, 'NewAttentionIcon')
            self.bus.signal(ITEM_PATH, SNI, 'NewStatus', 's', ('NeedsAttention' if lk['state'] == 'needs' else 'Active',))
        self.bus.signal(ITEM_PATH, SNI, 'NewTitle')
        self.bus.signal(ITEM_PATH, SNI, 'NewToolTip')
        self.bus.signal(MENU_PATH, MENU, 'LayoutUpdated', 'ui', (self.rev, 0))

    def serve(self, poll: float = POLL) -> int:
        self.refresh()
        self.register()
        next_look = time.monotonic() + poll
        while not self.done:
            self.bus.dispatch(self.bus.read(timeout=max(0.05, next_look - time.monotonic())))
            if time.monotonic() >= next_look:
                self.refresh()
                next_look = time.monotonic() + poll
        self.popup.close()
        return 0


# ---- the command ---------------------------------------------------------------------------------------------

def popup_dir() -> str:
    """The popup browser's own profile, beside the run's notes."""
    try:
        from agent_runner.config import cfg
        return str(cfg().notes('tray-browser'))
    except (SystemExit, Exception):  # noqa: BLE001 - outside a project: a temporary one
        import tempfile
        return os.path.join(tempfile.gettempdir(), 'agent-runner-tray-browser')


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog='agent-runner tray', description=(
        'A tray icon for the run: left click opens the mini run page, right click a menu. '
        '--waybar prints a Waybar custom module instead; --popup opens the mini run page once.'))
    ap.add_argument('--waybar', action='store_true', help="Waybar's custom module: a JSON line every few seconds")
    ap.add_argument('--popup', action='store_true', help='open (or close) the mini run page window, then end')
    ap.add_argument('--once', action='store_true', help='with --waybar: one line, then end')
    a = ap.parse_args(argv)
    if a.popup:
        url = mini_url(page_url())
        if not url:
            print('agent-runner tray: no run is up here, so there is no run page to open', file=sys.stderr)
            return 1
        print(Popup(popup_dir()).open(url) if not _profile_close(popup_dir()) else 'closed')
        return 0
    if a.waybar:
        while True:
            print(waybar_line(look(snapshot(page_url()))), flush=True)
            if a.once:
                return 0
            time.sleep(POLL)
    from agent_runner import plat
    if plat.WINDOWS:  # F822: the notification area
        from agent_runner import tray_windows
        try:
            return tray_windows.serve()
        except OSError as e:
            print(f'agent-runner tray: no tray here: {e}', file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 0
    if sys.platform == 'darwin':
        print("agent-runner tray: the tray icon is drawn on Linux desktops only so far; open the run page's "
              '?mini=1 view in a small window meanwhile', file=sys.stderr)
        return 2
    try:
        return Tray(popup=Popup(popup_dir())).serve()
    except OSError as e:
        print(f'agent-runner tray: no tray here: {e}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


def _profile_close(data_dir: str) -> bool:
    """--popup's toggle across runs of the command: a popup still open (its profile locked by a live browser) closes."""
    pid = _profile_pid(data_dir, wait=0)
    if pid and _alive(pid, data_dir):
        os.kill(pid, 15)
        return True
    return False
