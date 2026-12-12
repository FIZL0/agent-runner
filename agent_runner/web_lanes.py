"""F773: the main-has-moved notice (branch_notice) on a branch's place in the run app.

    lane_rows()                      the snapshot's `lanes`: each lane branch main has moved past, {lane, main, html,
                                     commits: [{sha, subject}]} (newest first); [] when none is behind
    lane_bring_in(lane, way, shas)   a bring-in button: files the task `branch_notice.bring_in_task` writes, `plan add F`

Nothing is brought in by itself: a button files a task that targets the lane, tested by the gate as any other."""
from __future__ import annotations

import time

from agent_runner import branch_notice as N, branch_queue as lanes
from agent_runner import ui_model as U

_CACHE: dict = {'at': 0.0, 'rows': []}
TTL = 30  # seconds a read of the lanes is kept: a snapshot is drawn every few seconds


def _no(out: str) -> dict:
    return {'ok': False, 'code': 2, 'out': out, 'argv': []}


def rows_for(root, main: str) -> list[dict]:
    out = []
    for name in lanes.names(root):
        n = N.notice_for(root, name, main)
        if n.moved:
            out.append({'lane': name, 'main': main, 'html': N.html(n),
                        'commits': [{'sha': s, 'subject': t} for s, t in n.commits[::-1]]})
    return out


def lane_rows(now: float | None = None) -> list[dict]:
    from agent_runner import state as S
    now = time.time() if now is None else now
    if now - _CACHE['at'] < TTL:
        return _CACHE['rows']
    try:
        rows = rows_for(S.ROOT, S.default_branch())
    except Exception:  # noqa: BLE001 - costs the notices, not the snapshot
        return []  # not cached: the next snapshot reads again
    _CACHE.update(at=now, rows=rows)
    return rows


def lane_bring_in(lane: str, way: str, shas=None) -> dict:
    from agent_runner import state as S
    shas = [s for s in (shas or []) if isinstance(s, str) and s.isalnum()]
    try:
        text = N.bring_in_task(lane, way, shas, S.default_branch())
    except (ValueError, TypeError) as e:
        return _no(str(e))
    r = U.call(['plan', 'add', 'F', text])
    _CACHE['at'] = 0.0
    return r


U.ACTIONS.update({'lane_bring_in': lane_bring_in})
