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


def live_red_main_and_code_change():
    """T214: B1229's live check, on a real loop.Run and merge queue in a temp project: main's gate is red, changed
    code waits for a restart past restart_wait, and two tasks finish: the critical fix lands at once, the other is
    held, then goes in (past restart_wait) and lands on the now green main; the restart is let through at the end."""
    import subprocess
    import tempfile
    from unittest import mock
    from agent_runner import loop, state as RR

    def g(d, *a):
        r = subprocess.run(['git', *a], cwd=str(d), capture_output=True, text=True)
        assert r.returncode == 0, (a, r.stdout, r.stderr)
        return r.stdout

    d = Path(tempfile.mkdtemp()) / 'redlive'
    d.mkdir()
    g(d, 'init', '-q', '-b', 'main')
    (d / 'plan').mkdir()
    (d / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **C1** (follow-up, critical) fix main\n'
                                    '- [ ] **N1** other work\n', encoding='utf-8')
    (d / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (d / 'check.py').write_text('import os, sys\nsys.exit(1 if os.path.exists("BROKEN") else 0)\n')
    (d / 'BROKEN').write_text('red\n')
    (d / 'runner.toml').write_text(f'[run]\ntest = "python3 check.py"\nmin_free_gb = 0\nremote = false\n'
                                   f'repair_merges = false\nmerge_queue = true\nrestart_wait = 60\n'
                                   f'home = "{(d.parent / "home").as_posix()}"\n', encoding='utf-8')
    (d / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    g(d, 'add', '-A')
    g(d, 'commit', '-q', '-m', 'start')
    for tid, how in (('C1', 'rm'), ('N1', 'add')):
        g(d, 'checkout', '-q', '-b', f'task/{tid}')
        if how == 'rm':
            g(d, 'rm', '-q', 'BROKEN')
        else:
            (d / 'n1.txt').write_text('ok\n')
            g(d, 'add', '-A')
        g(d, 'commit', '-q', '-m', f'{tid} work')
        g(d, 'checkout', '-q', 'main')
    RR.init(d)
    run = loop.Run(mock.Mock(), 1, False, 'main', '', 30, 20, 5)
    run.restart_due, run.restart_since = True, time.time()  # changed code waits for the restart
    busy = type('T', (), {'name': 'merge:X9', 'is_alive': lambda s: True})()
    run.merging.append(busy)  # a merge under way keeps putting the restart off
    # T289: the queue starts no gate until both tasks are in it; else, under load, N1's gate could run on red main
    # before C1 was queued, and fail (what this live check races, not a clock)
    import threading
    go, real_tick = threading.Event(), merge_run.QueueRun.tick
    held_tick = mock.patch.object(merge_run.QueueRun, 'tick', lambda q: real_tick(q) if go.is_set() else None)
    held_tick.start()
    run.merge_in('N1', 0, '(unknown)')
    run.merge_in('C1', 0, '(unknown)')
    end = time.time() + 600
    while time.time() < end and not any({'N1', 'C1'} <= set(q.queue.order()) for q in list(merge_run._RUNS.values())):
        time.sleep(0.05)
    go.set()
    held_tick.stop()
    check('live: with the merge queue no finished task waits for the restart', not run.held_merges)
    restarted = []
    with mock.patch.object(U, 'auto_upgrade', lambda m: None), mock.patch.object(U, 'watch_code', lambda m: None), \
            mock.patch.object(U, 'restart_if_upgraded', lambda: restarted.append(1)), \
            mock.patch.dict(U.CODE, {'held': True}), mock.patch.object(U, 'on_person', lambda r: False):
        run.restart_since = time.time() - 61  # the restart has waited past restart_wait meanwhile
        U.upgrade_tick(run)
        check('live: no restart while merges run', not restarted)
        for th in [t for t in run.merging if t is not busy]:
            th.join(600)
        files = g(d, 'ls-tree', '-r', '--name-only', 'main').split()
        check('live: the fix landed on red main', 'BROKEN' not in files)
        check('live: the other task landed on the green main', 'n1.txt' in files)
        subjects = [s for s in g(d, 'log', '--first-parent', '--reverse', '--format=%s', 'main').splitlines()
                    if s.startswith(('C1', 'N1'))]
        check('live: the critical fix landed first', bool(subjects) and subjects[0].startswith('C1'))
        run.merging[:] = [t for t in run.merging if t is not busy and t.is_alive()]
        U.upgrade_tick(run)
        check('live: the restart goes ahead once no merge runs', restarted)


live_red_main_and_code_change()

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

# B1262: a merge that never ends does not hold auto_upgrade past restart_wait
seen = []
U.auto_upgrade = lambda m: seen.append(m)
r = FakeRun(None)
U.CODE['held'] = False
U.upgrade_tick(r)
check('auto_upgrade waits while a merge is fresh', seen == [True])
r.merging_since = time.time() - merge_run.restart_wait() - 1
U.upgrade_tick(r)
check('auto_upgrade goes ahead once merges ran past restart_wait', seen[-1] is False)
r.merging = []
U.upgrade_tick(r)
check('no merge: the clock is reset', r.merging_since is None and seen[-1] is False)

# B1266: the upgraded code's restart is not held for ever by a merge that never ends
restarts = []
U.restart_if_upgraded = lambda: restarts.append(1)
U.CODE['held'] = True
r = FakeRun(time.time())
U.upgrade_tick(r)
check('a fresh due restart waits for the merge under way', not restarts)
r.restart_since = time.time() - 2 * merge_run.restart_wait() - 1
U.upgrade_tick(r)
check('a stuck merge no longer holds the restart past twice restart_wait', restarts == [1])
U.CODE['held'] = False

# B1302: with changed code held (no RESTART set, no new version), the stuck path really restarts, logged once
from agent_runner import watch_upgrade as WU
real_run, calls = WU.restart_run, []
WU.restart_run = lambda: calls.append(1)
WU.installed_version = lambda: None
U.restart_if_upgraded = WU.restart_if_upgraded
U.CODE['held'] = True
WU.RESTART[0] = False
LOGS.clear()
r = FakeRun(time.time() - 2 * merge_run.restart_wait() - 1)
U.upgrade_tick(r)
check('B1302: stuck merge, code held: restart_run called once', calls == [1])
U.upgrade_tick(r)
check('B1302: the restarting-anyway line is logged once', sum('restarting anyway' in x for x in LOGS) == 1)
WU.restart_run = real_run
WU.RESTART[0] = False
U.CODE['held'] = False

sys.exit(1 if FAILED else 0)
