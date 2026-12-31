"""B1045: which chats a person has open on the run page, so an idle close never ends one on screen.

The page pings `chat_focus` every FOCUS_PING s for the chat it shows (per viewer: one browser tab), with whether the
tab is visible. A chat is on the page while a ping came within FOCUS_OPEN s (the tab is open on it), or it was
seen in a visible tab within the last `control_idle` (it was focused lately)."""
from __future__ import annotations

import json
import re
import time

from agent_runner import state as S

FOCUS_PING = 30  # s between the page's pings (090-chats.js FOCUS_PING_MS)
FOCUS_OPEN = 10 * FOCUS_PING  # s a ping keeps a chat counted as open in a page (a hidden tab's timer may run once a minute)
FOCUS_FILE = 'chat_focus.json'
FOCUS_GRACE = 1800  # B1287: s a chat seen in a tab stays pinned after the tab left it (under a shorter control_idle, that)


def _path():
    return S.C.notes(FOCUS_FILE) if S.C else None


def _load() -> dict:
    p = _path()
    try:
        d = json.loads(p.read_text(encoding='utf-8')) if p and p.is_file() else {}
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def record(viewer: str, chat: str, visible: bool, now: float | None = None) -> None:
    """Viewer `viewer` shows `chat` ('' for none); `visible`: its tab is in front."""
    p = _path()
    if not p:
        return
    now = time.time() if now is None else now
    d = {v: r for v, r in _load().items() if isinstance(r, dict) and now - r.get('ping', 0) < 86400}
    old = d.get(viewer) or {}
    seen = {c: t for c, t in (old.get('seen') if isinstance(old.get('seen'), dict) else {}).items() if now - t < 86400}
    if visible and chat:
        seen[chat] = now
    d[viewer] = {'chat': chat, 'ping': now, 'seen': seen}
    try:
        p.write_text(json.dumps(d), encoding='utf-8')
    except OSError:
        pass


def on_page(n: int, idle: float, now: float | None = None) -> bool:
    """Chat c`n` is open in a page (a ping within FOCUS_OPEN) or was focused within `idle` s."""
    now = time.time() if now is None else now
    for r in _load().values():
        if not isinstance(r, dict):
            continue
        if r.get('chat') == f'c{n}' and now - r.get('ping', 0) < FOCUS_OPEN:
            return True
        seen = r.get('seen') if isinstance(r.get('seen'), dict) else {}
        if idle and now - seen.get(f'c{n}', 0) < min(idle, FOCUS_GRACE):  # B1287: a closed tab pins it FOCUS_GRACE at most
            return True
    return False


def chat_focus(viewer: str = '', chat: str = '', visible: bool = True) -> dict:
    """The page's ping: viewer `viewer` shows chat `chat` (cN, or '' for none)."""
    if not re.fullmatch(r'[\w-]{1,64}', str(viewer)) or not re.fullmatch(r'(c\d+)?', str(chat)):
        return {'ok': False, 'code': 2, 'out': f'chat_focus: a viewer and a chat, not {viewer!r} {chat!r}', 'argv': []}
    record(viewer, chat, bool(visible))
    return {'ok': True, 'code': 0, 'out': '', 'argv': []}


from agent_runner import ui_model as U  # noqa: E402

U.ACTIONS['chat_focus'] = chat_focus
