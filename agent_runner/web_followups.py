"""F875: the Follow-ups list's actions (the list is `ui_model_followups`, in the snapshot as `followups`).

    followup_start(tid)   Start: `plan edit ID --pri normal`, so it queues like other work
    followups_start(ids)  Start all: the same for each id

Drop is the page's `drop` action, as everywhere else."""
from __future__ import annotations

from agent_runner import ui_model as U


def _no(out: str) -> dict:
    return {'ok': False, 'code': 2, 'out': out, 'argv': []}


def _bad_id(tid) -> bool:
    return not isinstance(tid, str) or not U.TASK_ID.fullmatch(tid)


def followup_start(tid: str) -> dict:
    if _bad_id(tid):
        return _no(f'followup_start: a task id (F72), not {tid!r}')
    return U.call(['plan', 'edit', tid, '--pri', 'normal'])


def followups_start(ids: list) -> dict:
    if not isinstance(ids, list) or not ids or any(_bad_id(t) for t in ids):
        return _no(f'followups_start: a list of task ids, not {ids!r}')
    res = [followup_start(t) for t in ids]
    bad = [r for r in res if not r.get('ok')]
    return bad[0] if bad else {**res[-1], 'out': '\n'.join(str(r.get('out', '')) for r in res)}


U.ACTIONS.update({'followup_start': followup_start, 'followups_start': followups_start})
