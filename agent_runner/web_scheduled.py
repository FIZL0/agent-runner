"""F595: the run page's Scheduled list's own actions (the list is `until_watch.scheduled`, in the snapshot as `scheduled`).

    scheduled_start(tid)       Start now: `plan unblock ID NOTE`, so a run starts it without waiting for its date
    scheduled_date(tid, date)  Change date: `plan block ID --until date:YYYY-MM-DD WHY` (the last block is the one that counts)

Drop is the page's `drop` action, as everywhere else."""
from __future__ import annotations

import datetime as dt
import re

from agent_runner import ui_model as U

DAY = re.compile(r'\d{4}-\d{2}-\d{2}')


def _no(out: str) -> dict:
    return {'ok': False, 'code': 2, 'out': out, 'argv': []}


def _bad_id(tid) -> bool:
    return not isinstance(tid, str) or not U.TASK_ID.fullmatch(tid)


def scheduled_start(tid: str) -> dict:
    """Start now: the task stops waiting for its date."""
    if _bad_id(tid):
        return _no(f'scheduled_start: a task id (F72), not {tid!r}')
    return U.call(['plan', 'unblock', tid, 'started now in the run app, before its date'])


def scheduled_date(tid: str, date: str) -> dict:
    """Change date: the task waits for `date` (YYYY-MM-DD, today or later) instead."""
    if _bad_id(tid):
        return _no(f'scheduled_date: a task id (F72), not {tid!r}')
    try:
        day = dt.date.fromisoformat(date) if isinstance(date, str) and DAY.fullmatch(date) else None
    except ValueError:
        day = None
    if not day:
        return _no(f'Not a date: {date!r}')
    if day < dt.date.today():
        return _no('Pick today or a later day')
    return U.call(['plan', 'block', tid, '--until', f'date:{day.isoformat()}', f'scheduled for {day.isoformat()} in the run app'])


U.ACTIONS.update({'scheduled_start': scheduled_start, 'scheduled_date': scheduled_date})
