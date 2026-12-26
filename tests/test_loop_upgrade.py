"""B1229: a due restart never holds a merge for ever (loop_upgrade)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tests._check  # noqa: F401  (isolates git and env)
from agent_runner import loop_upgrade as U, merge_run, sched

FAILED = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        FAILED.append(name)


class FakeRun:
    def __init__(self, since):
        self.branch = 'main'
        self.restart_due = True
        self.restart_since = since
        self.held_merges = []
        self.merging = [type('T', (), {'name': 'merge:X1', 'is_alive': lambda s: True})()]  # a merge thread waiting on the held fix (B1239 reads threads)
        self.merged = []

    def merge_in(self, tid, n, sid):
        self.merged.append(tid)


U.git = lambda *a, **k: type('R', (), {'stdout': 'abc\n', 'returncode': 0})()
U.stack.fork = lambda tid, b: 'main'
U.keep_held = lambda held: None
U.log = lambda m: LOGS.append(m)
U.P.release = lambda tid: False
merge_run.on = lambda: False
LOGS = []
sched.critical_tasks = lambda branch: frozenset({'B1'})

# a critical main-fix finishing while a restart is due merges at once
r = FakeRun(time.time())
check('critical fix is not held', not U.hold_merge(r, 'B1', 1, 's') and not r.held_merges)
# an ordinary task is held while the restart is fresh
check('normal task is held at first', U.hold_merge(r, 'F2', 2, 's') and r.held_merges)

# a held merge past restart_wait goes in, with one log line, though merges never end
r.restart_since = time.time() - merge_run.restart_wait() - 1
U.stopping = lambda: False
U.auto_upgrade = lambda m: None
U.watch_code = lambda m: None
U.CODE['held'] = True
U.on_person = lambda run: False
U.restart_if_upgraded = lambda: None
LOGS.clear()
U.upgrade_tick(r)
check('held merge past restart_wait merges', r.merged == ['F2'] and not r.held_merges)
check('one log line', len(LOGS) == 1 and 'F2' in LOGS[0])
check('a new finish past restart_wait is not held', not U.hold_merge(r, 'F3', 3, 's'))

sys.exit(1 if FAILED else 0)
