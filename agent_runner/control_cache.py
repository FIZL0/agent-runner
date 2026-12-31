"""C115: control session transcript cache and dead note pruning (C113), split from control_misc."""
from __future__ import annotations

import os
import time

from agent_runner import control as K, state  # state.C at call time

_STATE_CACHE: dict[str, tuple[tuple[int, int], dict]] = {}
_PRUNED_AT = 0.0
NOTE_KEEP_DAYS = 14


def cached_state(sid: str) -> dict:
    """`control_state` of session `sid`'s transcript, parsed again only when the file's size or mtime changed."""
    path = K.transcript(sid) if sid else None
    if not path:
        return K.control_state(K.entries(sid, skip_bad=True)) if sid else {}
    try:
        s = os.stat(path)
    except OSError:
        return K.control_state(K.entries(sid, skip_bad=True))  # no file to key on: parse, never cache
    mark = (s.st_size, s.st_mtime_ns)
    hit = _STATE_CACHE.get(path)
    if hit and hit[0] == mark:
        return hit[1]
    st = K.control_state(K.entries(sid, skip_bad=True))
    if len(_STATE_CACHE) > 200:
        _STATE_CACHE.clear()
    _STATE_CACHE[path] = (mark, st)
    return st


def prune_notes(now: float | None = None, every: float = 3600.0, days: int = NOTE_KEEP_DAYS) -> int:
    """Delete `<sid>.login` and `<sid>.model` notes of sessions untouched for `days` days; at most once per
    `every` seconds. Returns how many it removed."""
    global _PRUNED_AT
    now = time.time() if now is None else now
    if state.C is None:  # B1318: no repository loaded (a test, a page snapshot): nothing to prune
        return 0
    if now - _PRUNED_AT < every:
        return 0
    _PRUNED_AT = now
    gone = 0
    if state.C is None:  # B1324: no runner loaded (a snapshot built in a test or a bare view)
        return 0
    try:
        files = [f for pat in ('*.login', '*.model') for f in state.C.notes('').glob(pat)]
    except (OSError, AttributeError):  # B1320: no project loaded (state.C None, as in tests)
        return 0
    for f in files:
        try:
            if now - f.stat().st_mtime > days * 86400:
                f.unlink()
                gone += 1
        except OSError:
            pass
    return gone
