"""B1034: a tested merge held by uncommitted edits in the main checkout for over ASK_AFTER s raises one Needs you
item: an ask file for the task (`asks.ask_file`) saying what to do, written once per hold, beside the STOPPED
alarm `loop` repeats every REMIND_EVERY. `forget` (the edits are gone, the merge goes on) clears it."""

from __future__ import annotations

import json
import os
import time

from agent_runner import state as S

ASK_AFTER = 30 * 60  # s a merge may wait on a person's edits before it asks them under Needs you
_ASKED: set[str] = set()  # tasks asked about during this hold


def held(tid: str, why: str, since: float, now: float | None = None, c=None) -> bool:
    """Called while `tid`'s merge waits on the main checkout's edits since `since`: past ASK_AFTER, write its ask
    file once. True when it was written by this call."""
    from agent_runner import asks
    if tid in _ASKED or (now if now is not None else time.time()) - since <= ASK_AFTER:
        return False
    _ASKED.add(tid)
    f = asks.ask_file(tid, c)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f'{tid}.json-tmp')
    tmp.write_text(json.dumps({
        'summary': f'Commit or move aside your unsaved edits in the main checkout: {tid} is tested and cannot merge',
        'where': 'the main checkout of the project',
        'steps': ['Commit your edits there, or move them to a branch of their own'],
        'expect': [f'{tid} merges within a minute'],
        'held_by_edits': why}, ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, f)
    S.alarm(f'{tid} needs you: still not merging after 30 min', f'{why}. Commit those edits, or move them aside.')
    return True


def forget(tid: str, c=None) -> None:
    """The hold is over: take its ask file away (only one this module wrote)."""
    from agent_runner import asks
    _ASKED.discard(tid)
    f = asks.ask_file(tid, c)
    try:
        if 'held_by_edits' in json.loads(f.read_text(encoding='utf-8')):
            f.unlink()
    except (OSError, ValueError, TypeError):
        pass


def cards(c=None) -> list[dict]:
    """F697: a Needs you row per held merge's ask file (no plan line is blocked for it)."""
    from agent_runner import asks
    d = asks.ask_file('x', c).parent
    out = []
    for f in sorted(d.glob('*.json')) if d.is_dir() else []:
        try:
            a = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(a, dict) or 'held_by_edits' not in a:
            continue
        s = a.get('summary', '')
        out.append({'label': 'BLOCKED', 'id': f.stem, 'concept': '', 'title': f'{f.stem} held by edits', 'what': s,
                    'url': '', 'ask': s, 'ask_short': s, 'age': '', 'detail': a.get('held_by_edits', ''),
                    'edits_held': True, 'options': [], 'answers': []})
    return out
