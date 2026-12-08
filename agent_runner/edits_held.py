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
    if tid not in _ASKED:
        return
    _ASKED.discard(tid)
    f = asks.ask_file(tid, c)
    try:
        if 'held_by_edits' in json.loads(f.read_text(encoding='utf-8')):
            f.unlink()
    except (OSError, ValueError, TypeError):
        pass
