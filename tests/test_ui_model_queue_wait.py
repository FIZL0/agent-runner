#!/usr/bin/env python3
"""B994: a queued task held back by files a taken task has touched beyond its line reads the scheduler's wait,
not Ready."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _check import check, eq, report  # noqa: E402
from _web import logic_js  # noqa: E402

from agent_runner import sched, status  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402

TODO = """# TODO
- [ ] **B1** Taken task | files: a.py
- [ ] **B2** Queued task | files: b.py
- [ ] **B3** Other task | files: c.py
"""


def why():
    """The dry run as sched.explain words it: B1 (taken by hand) has touched b.py, which its line does not name."""
    queued = ('B2', '', {'b.py'}, set())
    busy = ('B1', '', {'a.py', 'b.py'}, set(), {'a.py'})  # line's files plus touched(), as held() builds it
    check(sched.clash(queued, busy, set()), 'the scheduler holds B2 back on the touched file')
    return {'B1': ('running', 'taken by hand (`take`)'), 'B2': sched.clash_why(queued, busy, set()),
            'B3': ('free', '')}


def test_row_carries_wait():
    ls = TODO.splitlines()
    with mock.patch.object(status, '_cached_why', why):
        rows = {q['id']: q for q in U.queue_rows(ls, {})}
    eq(rows['B2'].get('sched_wait'), 'waits for files: b.py held by B1', 'the wait line on the held row')
    check('sched_wait' not in rows['B3'], 'a free row has none', rows['B3'])
    with mock.patch.object(status, '_cached_why', lambda: None):
        check('sched_wait' not in {q['id']: q for q in U.queue_rows(ls, {})}['B2'], 'no dry run: no words')
    if not shutil.which('node'):
        print('  (node missing: skipped)')
        return
    r = logic_js([['planWords', rows['B2'], [], list(rows.values())], ['planWords', rows['B3'], [], list(rows.values())]])
    eq(r[0], 'Waits for files: b.py held by B1', 'the Work tab shows it')
    eq(r[1], 'Ready to start when a slot is free', 'the free one reads Ready')


if __name__ == '__main__':
    raise SystemExit(report([test_row_carries_wait]))
