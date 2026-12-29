"""C107: the merge queue as rows and lines (F767f), split from ui_model_queue: status and the run page show it."""

from __future__ import annotations

import time


# --- F767f: the merge queue, in order, each entry's state (status and the run page show it for Finishing up)
def merge_queue_rows(st: dict, titles: dict | None = None, now: float | None = None) -> dict:
    """The run state's `merge_queue` ({'entries': [{'id', 'state', 'since'}], 'gates': N}) as rows in queue order:
    each with `words` (Gate running 4 min, Passed, waits for the one ahead, Being repaired, Waiting for a gate) and
    `gates`/`running`: how many gates may run at once and how many run now. Empty when no queue runs."""
    mq = (st or {}).get('merge_queue') or {}
    entries, titles = mq.get('entries') or [], titles or {}
    now = time.time() if now is None else now
    held = bool((st or {}).get('paused'))  # B1292: the run is paused: its clock stops at the pause
    if held and (st or {}).get('paused_since'):
        now = min(now, float(st['paused_since']))
    rows = []
    for i, e in enumerate(entries):
        tid, state = str(e.get('id') or ''), str(e.get('state') or 'pending')
        mins = int(max(0, now - float(e['since'])) // 60) if e.get('since') else None
        if state == 'testing' and e.get('paused'):
            words = 'Gate paused for limits'  # B1173: stopped until the usage limits reset
        elif state == 'testing' and e.get('wait'):
            words = 'Waits for a free test run'  # F852: the cap on test runs at once holds it
        elif state == 'testing' and held:
            words = 'Gate paused' + (f' {mins} min' if mins is not None else '')
        elif state == 'testing':
            words = 'Gate running' + (f' {mins} min' if mins is not None else '')
        elif state == 'passed':
            words = 'Passed, landing' if i == 0 else 'Passed, waits for the one ahead'
        elif state == 'repair':  # B1224: repair sessions run one at a time; the rest wait for one
            words = 'Being repaired' if e.get('repairing') else 'Waits for a repair'
        elif e.get('waits'):  # B1257: held by its after: tasks, not yet on main
            words = 'Waits for ' + ', '.join(str(w) for w in e['waits'])
        else:
            words = 'Waiting for a gate'
        rows.append({'id': tid, 'title': titles.get(tid, '') or str(e.get('title') or ''), 'state': state,
                     'words': words, 'place': i + 1, 'minutes': mins})
    return {'rows': rows, 'gates': int(mq.get('gates') or 0),
            'running': sum(1 for e in entries if e.get('state') == 'testing'
                           and not e.get('wait') and not e.get('paused'))}  # B1267: held ones do not run


def queue_busy(st: dict) -> int:
    """B1224: how much of the merge queue runs now (gates running, a repair session): the run is not Stalled
    while any does, even with no task slot busy."""
    entries = ((st or {}).get('merge_queue') or {}).get('entries') or []
    return sum(1 for e in entries if e.get('state') == 'testing' or e.get('repairing'))


def merge_queue_lines(st: dict, titles: dict | None = None, now: float | None = None) -> list[str]:
    """`status`'s lines for the merge queue: a heading with the gates at once, then one line per entry in order."""
    q = merge_queue_rows(st, titles, now)
    if not q['rows']:
        return []
    out = [f"merge queue: {len(q['rows'])} in order, {q['running']} of {q['gates'] or '?'} gates running"]
    out += [f"  {r['place']}. {r['id']}{' ' + r['title'] if r['title'] else ''}: {r['words']}" for r in q['rows']]
    return out
