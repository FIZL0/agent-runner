"""C45: the run page's web.py, the snapshot the page gets, its extras and the chat order.

A module of its own; `web` re-exports its names."""

from __future__ import annotations

import html
import json
import re
import shutil
import socket
import threading
import time
from pathlib import Path

from agent_runner import session_frame, watch
from agent_runner import state as S
from agent_runner import ui_model as U
from agent_runner.web_home import home_port
from agent_runner import web_urls
from agent_runner import control_focus  # noqa: F401  B1045: its chat_focus action
from agent_runner.web_urls import BOOT, TICK

REST = 10.0  # B1352: s between builds at most, while nothing in the snapshot changed (a STATE change or an action builds at once)



# --- the server -------------------------------------------------------------------------------------------------

class Snapshots:
    """The snapshot, made at most once per TICK however many pages watch it."""

    def __init__(self, make, glance=None):
        self.make, self.lock, self.at, self.last = make, threading.Lock(), 0.0, ''
        self.glance = glance  # B1241: what a stream says first while no snapshot is built yet (run_glance)
        self.gen, self.state_at = 0, None  # B850b: bumped when the cache is dropped; STATE's last stamp
        self.every = TICK  # B1352: s between builds; doubles up to REST while the snapshot comes out the same

    def fresh(self) -> None:
        """B850b: drop the cached snapshot (an action answered, STATE changed): every stream sends anew at once."""
        with self.lock:
            self.at, self.gen, self.every = 0.0, self.gen + 1, TICK

    def changed(self) -> int:
        """B850b: the cache's generation, after dropping it when the run's STATE file changed since the last look."""
        try:
            st = S.C.notes('STATE').stat()
            stamp = (st.st_mtime_ns, st.st_size)
        except (OSError, AttributeError):  # no project or no STATE yet
            stamp = None
        with self.lock:  # one stream drops the cache once per change, however many streams look
            if stamp != self.state_at:
                self.state_at, self.at, self.gen, self.every = stamp, 0.0, self.gen + 1, TICK
            return self.gen

    def get(self) -> str:
        # B901: build under its own lock; while one stream builds, others get the last snapshot at once
        building = self.__dict__.setdefault('building', threading.Lock())
        with self.lock:
            if not (time.monotonic() - self.at >= self.every or not self.last):
                return self.last
            have = bool(self.last)
        if not building.acquire(blocking=not have):
            return self.last
        try:
            with self.lock:
                if self.last and time.monotonic() - self.at < self.every:
                    return self.last
            for _ in range(3):  # B1299a: a build begun before a press (fresh) is built again, not kept
                with self.lock:
                    began = self.gen
                try:
                    snap = with_chat_order(self.make())
                except Exception as e:  # noqa: BLE001 - a bad read shows on the page, it does not end the stream
                    snap = {'error': f'{type(e).__name__}: {e}'}
                with self.lock:
                    if self.gen != began and _ < 2:
                        continue
                    body = json.dumps(snap, ensure_ascii=False)
                    # B1352: a run at rest is built less often (a build costs a good part of a second on a big plan);
                    # `at` (when it was built) is left out of what counts as the same
                    key = json.dumps({**snap, 'at': None}, ensure_ascii=False) if isinstance(snap, dict) else body
                    self.every = min(self.every * 2, REST) if key == self.__dict__.get('key') else TICK
                    self.key = key
                    if body != self.__dict__.get('body') or not self.last:  # a new number only for a new state
                        self.body, self.seq = body, self.__dict__.get('seq', 0) + 1  # B1299a: rises within one boot
                        if isinstance(snap, dict):
                            snap = {**snap, 'seq': self.seq}  # a copy: a maker may hand back the same dict
                        self.last = json.dumps(snap, ensure_ascii=False)
                    last = self.last
                    self.at = time.monotonic() if self.gen == began else 0.0
                return last
        finally:
            building.release()


def page_html(home: bool = False) -> bytes:
    """F79: the run app. Its light and dark looks follow the browser's setting (`[ui] theme` is the terminal
    UI's). F134: `home`
    is Runner Home's own page (HOME_PAGE): the All projects view and the project switcher, no run behind it."""
    page = web_urls.PAGE_TEXT.replace('/*PAGE_PRINT*/', web_urls.PAGE_PRINT, 1)
    page = page.replace('/*UI_THEMES*/', ui_themes_css(), 1)  # F473
    if home:
        page = page.replace('/*HOME_PAGE*/false', 'true', 1).replace(
            '<title>agent-runner</title>', '<title>Runner Home</title>', 1)
    else:  # B153: the project's name as the window title ('ifizbox · runner'), before the script runs
        try:
            name = S.project()
        except Exception:  # noqa: BLE001 - no project initialised: the default title
            name = ''
        if name:
            page = page.replace('<title>agent-runner</title>', f'<title>{html.escape(name)} · runner</title>', 1)
    return page.encode('utf-8')


concept_options = U.concept_options  # C33: one option list, in ui_model


TTYD_PACKAGES = (('pacman', 'sudo pacman -S ttyd'), ('apt', 'sudo apt install ttyd'), ('dnf', 'sudo dnf install ttyd'),
                 ('zypper', 'sudo zypper install ttyd'), ('brew', 'brew install ttyd'),
                 ('winget', 'winget install tsl0922.ttyd'), ('scoop', 'scoop install ttyd'))


def ttyd_install_cmd(which=shutil.which) -> str:
    """B120: the command that installs ttyd here, from the first package manager found ('' when none is)."""
    return next((cmd for tool, cmd in TTYD_PACKAGES if which(tool)), '')


def with_extras(snap: dict) -> dict:
    """F79: what the run app shows beyond the snapshot: this machine's name, and each concept's options."""
    snap['machine'], snap['boot'] = socket.gethostname(), BOOT
    snap['page'], snap['restart_needed'] = web_urls.PAGE_PRINT, watch.RESTART_NEEDED[0]  # F149
    snap['session_look'] = session_frame.session_look()  # F114: the ground of a session's colours
    if snap.get('terminal_mode') == 'install':
        snap['ttyd_install'] = ttyd_install_cmd()  # B120: the page's one line on how to get it
    for c in snap.get('concepts') or []:
        c['options'] = [] if c.get('page') else concept_options(c.get('copy', ''))  # F457: a page is no concept
    snap['example'] = example_project()  # F194b: its page shows the walkthrough
    snap['home'] = home_address()  # B153: the project name top-left links to Runner Home
    snap['scheduled'] = scheduled_rows()  # F586: the tasks that wait for a date, soonest first
    from agent_runner import ui_model_followups
    snap['followups'] = ui_model_followups.snapshot_rows()  # F875: the low follow-ups held by followups = "ask"
    from agent_runner import web_lanes
    snap['lanes'] = web_lanes.lane_rows()  # F773: each branch main has moved past, with its notice
    return snap


def scheduled_rows() -> list[dict]:
    """F586: the Scheduled list (`until_watch.scheduled`) of the main checkout's TODO.md; [] when it cannot be read."""
    from agent_runner import plan as P, until_watch
    from agent_runner import state as S
    try:
        return until_watch.scheduled(P.lines(S.C.todo))
    except Exception:  # noqa: BLE001 - costs the list, not the snapshot
        return []


def example_project() -> bool:
    """F194b: is the run's project the example one (demo.py)? Only its page shows the walkthrough."""
    try:
        from agent_runner.demo import is_demo
        return S.ROOT is not None and is_demo(S.ROOT)
    except Exception:  # noqa: BLE001 - a run's page never fails over the walkthrough
        return False


def home_address() -> dict:
    """B153: Runner Home's port and token, for the run page's link to it on the host the page came from
    ({} while Home is not installed or has no token yet; the token file is only read, never made)."""
    try:
        port = home_port()
        if not port:
            return {}
        from agent_runner.home import config_dir
        token = (config_dir() / 'home.token').read_text(encoding='utf-8').strip()
        return {'port': port, 't': token} if token else {}
    except Exception:  # noqa: BLE001 - a run's page never fails over Home
        return {}


CHAT_ORDER_FILE = 'chat_order.json'  # F133: the sidebar's pinned chats, in their order, in the notes dir


def pin_list(names: list[str], saved: dict | None) -> list[str]:
    """F133, F201: the pinned chats of `names`, in their saved order. A file from before F201 also keeps an `order`
    of every chat: there the pins stand in that order. A chat that is gone (not in `names`) drops out."""
    saved = saved if isinstance(saved, dict) else {}
    order, pins = ([n for n in saved.get(k) or [] if isinstance(n, str)] for k in ('order', 'pins'))
    place = {n: i for i, n in enumerate(order)}
    return sorted(dict.fromkeys(n for n in pins if n in names), key=lambda n: place.get(n, len(order)))


def chat_order_path() -> Path | None:
    try:
        return S.C.notes(CHAT_ORDER_FILE)
    except Exception:  # noqa: BLE001 - no project, so no notes dir
        return None


def load_chat_order() -> dict:
    p = chat_order_path()
    try:
        d = json.loads(p.read_text(encoding='utf-8')) if p else {}
    except (OSError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def save_chat_order(order=None, pins=None, quiet=None, up=None) -> dict:
    """F133: the `chat_order` action: keep the sidebar's pinned chats, in their order (`pins`, cN names), for every
    page. F201: the rest sort by last activity, so `order` (a page from before) only orders the pins."""
    def names(v):
        return list(dict.fromkeys(n for n in v if isinstance(n, str) and re.fullmatch(r'c\d+', n))) \
            if isinstance(v, list) else None
    sections = {k: names(v) for k, v in (('quiet', quiet), ('up', up)) if v is not None}  # F507: dragged in or out of Quiet
    if None in sections.values():
        return {'ok': False, 'code': 2, 'out': 'chat_order: quiet and up are lists of chat names', 'argv': []}
    if (order is None and pins is None and not sections) or (order is not None and names(order) is None):
        return {'ok': False, 'code': 2, 'out': 'chat_order: order and pins are lists of chat names', 'argv': []}
    saved = load_chat_order()
    old = [n for n in saved.get('pins') or [] if isinstance(n, str)]
    pins = names(pins) if pins is not None else pin_list(old, saved)
    if pins is None:
        return {'ok': False, 'code': 2, 'out': 'chat_order: order and pins are lists of chat names', 'argv': []}
    if order is not None:
        pins = pin_list(pins, {'order': names(order), 'pins': pins})
    p = chat_order_path()
    if not p:
        return {'ok': False, 'code': 2, 'out': 'chat_order: no project here to keep it in', 'argv': []}
    from agent_runner.whole_write import write_whole
    kept = {'pins': pins}
    for k in ('quiet', 'up'):  # F507: kept as they were unless sent
        v = sections[k] if k in sections else [n for n in saved.get(k) or [] if isinstance(n, str)]
        if v:
            kept[k] = v
    write_whole(p, json.dumps(kept).encode('utf-8'))  # a snapshot never reads half a file
    return {'ok': True, 'code': 0, 'out': 'chat order kept', 'argv': []}


def with_chat_order(snap):
    """F133: the snapshot with the pinned chats in their order (`chat_pins`)."""
    if not isinstance(snap, dict) or 'error' in snap:
        return snap
    names = [s.get('name') for s in snap.get('sessions') or [] if isinstance(s, dict)
             and re.fullmatch(r'c\d+', str(s.get('name')))]
    saved = load_chat_order()
    snap['chat_pins'] = pin_list(names, saved)
    for k in ('quiet', 'up'):  # F507: the chats the person dragged into Quiet, and out of it
        snap[f'chat_put_{k}'] = [n for n in saved.get(k) or [] if n in names]
    return snap


def run_snapshot() -> dict:
    return with_extras(U.snapshot(terminal_base='.'))


def run_glance() -> dict:
    """B1241: whether the run is up and its state pill, read at once: what a fresh events stream says first, while the
    first full snapshot is built (many seconds when merges load the machine), so the page does not keep 'Not up'."""
    from agent_runner.ui_model_queue import _state
    from agent_runner.ui_model_snapshot import run_state
    up = S.run_up()
    state = run_state(up, _state(up))
    return {'up': up, 'run': {'state': state, 'say': state, 'tone': {'Running': 'ok', 'Paused': 'warn', 'Caps forced': 'warn',
                                                                      'Stopping': 'bad'}.get(state, '')}}




def ui_themes_css() -> str:
    """F473: the themes the page's UI settings offer, as CSS (theme.py's table; omarchy read now, from this machine)."""
    from agent_runner import theme
    try:
        return theme.page_css()
    except Exception:  # noqa: BLE001 - an unreadable colors.toml: the page keeps its own look
        return ''
