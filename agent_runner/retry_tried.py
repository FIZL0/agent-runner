"""B1136: the tasks a run tried once and will not start again until their line changes, put back in its pool.

A run tries a task once (`Run.tried`): one parked after a failed merge, or one that ended still open, waits for a
person. When every task left is one of those, the run sits idle and the run page says Stalled; `retry` (the run
page's 'Retry them') asks the up run to forget them, and its next tick may start them again.
"""

from __future__ import annotations

import sys

from agent_runner import state as S


def ask_path():
    """The mark `retry` leaves for the run (in the notes, beside STATE)."""
    return S.C.notes('RETRY_TRIED')


def cmd_retry(argv: list[str]) -> int:
    """`agent-runner retry`: the up run starts again the tasks it tried once this run."""
    if argv and argv[0] in ('-h', '--help'):
        print('usage: agent-runner retry\n\nThe run starts again the tasks it already tried once this run '
              '(parked after a failed merge, or ended still open).')
        return 0
    if S.C is None:
        S.init()
    if not S.run_up():
        print('no run is up: a new run tries every open task anyway', file=sys.stderr)
        return 1
    ask_path().write_text('all\n', encoding='utf-8')
    print('asked the run to try its tried tasks again')
    return 0


def tick(tried: set, log=None) -> list[str]:
    """The run's side: when `retry` asked, empty `tried` (the run's own set) and take the mark away; the ids put
    back, sorted."""
    p = ask_path()
    if not p.exists():
        return []
    try:
        p.unlink()
    except OSError:
        pass
    back = sorted(tried)
    tried.clear()
    if back and log:
        log(f'tried tasks back in the pool, asked from the run page: {", ".join(back)}')
    return back


def stalled_why(queue: list[dict], st: dict | None) -> dict:
    """What keeps a stalled run idle, in words, when it is that every ready task was tried once this run:
    {'words', 'ids', 'act': 'retry_tried'}; {} otherwise. `queue`: the snapshot's queue rows; `st`: STATE."""
    tried = {str(t) for t in (st or {}).get('tried') or ()}
    ready = [q['id'] for q in queue if q.get('state') in ('ready', 'critical') and not q.get('under_way')]
    ids = [t for t in ready if t in tried]
    if not ids or len(ids) != len(ready):
        return sched_why(ready, tried)
    n = len(ids)
    some = 'task was' if n == 1 else 'tasks were'
    return {'ids': ids, 'act': 'retry_tried',
            'words': f'{n} {some} tried once this run (parked after a failed merge, or ended still open), and a run '
                     f'does not start a task twice until its line changes: retry {"it" if n == 1 else "them"}.'}


def sched_why(ready: list[str], tried: set) -> dict:
    """B1137: a stalled run whose ready tasks were not (all) tried: why each does not start, from the scheduler's
    dry run (sched.explain, cached by status): {'words', 'ids'}; {} when it cannot be read or says they may start."""
    from agent_runner import status
    try:
        why = status._cached_why() or {}
    except Exception:  # noqa: BLE001 - costs the words, not the snapshot
        return {}
    said, ids = [], []
    for tid in ready:
        if tid in tried:
            said.append(f'{tid}: tried once this run')
            ids.append(tid)
            continue
        kind, detail = why.get(tid, ('free', ''))
        if kind == 'free':
            continue
        words = kind.replace('waiting for', 'waits for', 1)
        said.append(f'{tid} {words}: {detail}' if detail else f'{tid} {words}')
        ids.append(tid)
    if not ids:
        return {}
    return {'ids': ids, 'words': 'Nothing can start now: ' + '; '.join(said) + '.'}
