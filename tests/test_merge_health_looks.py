#!/usr/bin/env python3
"""C110: merge health looks and ticks: queueing, dropping, the old ask."""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tests'))
import _check  # noqa: E402
from _check import report  # noqa: E402
from agent_runner import merge_health as MH, merge_health_looks as LK, merge_health_tick as TK  # noqa: E402


def eq(what, got, want):
    _check.eq(got, want, what)


def check(what, ok, extra=''):
    _check.check(ok, what, extra)

T0 = dt.datetime(2026, 1, 2, 8, 0, 0)
NOW = (T0 + dt.timedelta(hours=10)).timestamp()


def log(*lines: tuple[int, str]) -> str:
    """Lines at minutes after T0."""
    return '\n'.join(f'=== {(T0 + dt.timedelta(minutes=m)).isoformat(timespec="seconds")} {s}' for m, s in lines)


HEALTHY = log((0, 'run started by Home start'),
              (1, 'slot 1: A1 (Next; a.py)'), (20, 'slot 1: A1 finished: A1: did it'),
              (20, 'A1: finished; in the merge queue (1 of 1)'),
              (21, 'A1: the gate tests what changed since abc ([run] test_since)'),
              (27, 'A1: merged, ticked'), (27, 'A1: pushed main -> origin'))

SLOW = log((0, 'run started'),
           *[x for i in range(4) for x in (
               (i * 5, f'S{i}: finished; in the merge queue'),
               (60 * i + 10, f'S{i}: the gate tests what changed since abc ([run] test_since)'),
               (60 * i + 65, f'S{i}: merged, ticked'))])

MISSED = log((0, 'run started'),
             (5, 'M1: finished; in the merge queue'),
             (6, 'M1: the gate tests what changed since abc ([run] test_since)'),
             (12, 'M1: merged, ticked'),
             (30, 'M2: finished; in the merge queue'),
             (31, 'M2: the gate tests what changed since abd ([run] test_since)'),
             (40, 'M2: test_web_x already fail without it; merged anyway'),
             (41, 'M2: merged, ticked'),
             (50, 'M3: test_a failed, then passed alone (load); counted as passing'),
             (55, 'M3: the gate passed on the rerun; test_b filed to be fixed'))

STALL = log((0, 'run started'),
            (10, 'slot 1: X1 finished: X1: done'),
            (10, 'X1: finished; in the merge queue (1 of 1)'),
            (12, 'X1: the gate tests what changed since abc ([run] test_since)'),
            (14, 'run crashed:'))

WAIT = log((0, 'run started'),
           (10, 'W1: finished; its merge waits for the restart on the changed code'),
           (500, 'W2: finished; in the merge queue'))

def old_ask():
    """C108c: an old open answer-which-change item is dropped in its own plan; none, nothing."""
    import os
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / 'plan').mkdir()
        (root / 'plan' / 'TODO.md').write_text(
            '- [ ] **T1** x\n- [~] **R33** (follow-up, low) Merge health: answer which recommended change to queue '
            '| files: a BLOCKED: DECIDE: x\n')
        (root / 'run').write_text('#!/bin/sh\necho "$3" >> "$PWD/dropped"\n')
        os.chmod(root / 'run', 0o755)
        out = []
        eq('old ask: dropped', (LK.drop_old_item(out.append, root), (root / 'dropped').read_text().split()), ('R33', ['R33']))
        (root / 'plan' / 'TODO.md').write_text('- [ ] **T1** x\n')
        eq('old ask: none, nothing dropped', LK.drop_old_item(out.append, root), '')


def looks():
    """C108a: a finding queues its look only when two checks in a row have it."""
    import os
    import subprocess
    from unittest import mock
    from agent_runner import project_hosts as ph
    logs = {'stall (here)': STALL}
    pub = lambda tid, src: (src, '')
    with tempfile.TemporaryDirectory() as d:
        home = Path(d)
        plan = home / 'repos' / 'agent-runner' / 'plan'
        plan.mkdir(parents=True)
        (plan / 'TODO.md').write_text('- [ ] **T1** x\n')
        runner = home / 'repos' / 'agent-runner' / 'run'
        runner.write_text('#!/bin/sh\nprintf -- "- [ ] **R9** $4\\n" >> "$PWD/plan/TODO.md"\n')
        os.chmod(runner, 0o755)
        stamp = home / 'cfg' / 'merge_health.json'
        out = []
        with mock.patch.object(ph, 'load', return_value={}):
            go = lambda n: TK.run_check(stamp, log=out.append, logs=logs, now=NOW + n, publish=pub, home=home, old_item=None)
            r1 = go(0)
            eq('looks: seen once queues nothing', (plan / 'TODO.md').read_text().count('[mh:'), 0)
            check('looks: pending, due after 30 min', r1['pending'] and TK.due(stamp, 6 * 3600, NOW + 1800)
                  and not TK.due(stamp, 6 * 3600, NOW + 600))
            go(1800)
            n = (plan / 'TODO.md').read_text().count('[mh:')
            check('looks: seen twice queues the look', n >= 1, n)
            go(3600)
            eq('looks: a third check adds none', (plan / 'TODO.md').read_text().count('[mh:'), n)
            out.clear()
            LK.queue_looks(MH.check(logs, NOW)[1], ['x'], out.append, home=home / 'none')
            eq('looks: no agent-runner project, no key seen: nothing', out, [])
            f = MH.check(logs, NOW)[1]
            LK.queue_looks(f, [x['key'] for x in f], out.append, home=home / 'none')
            check('looks: no agent-runner project gives a log line', any('no agent-runner project' in x for x in out), out)
        remote, calls = {'/r/plan/TODO.md': ''}, []
        def fake(h, script):
            calls.append(script)
            return '' if 'plan add' in script else remote['/r/plan/TODO.md']
        with mock.patch.object(ph, 'load', return_value={'agent-runner': {'ssh': 'hh', 'path': '/r'}}):
            LK.queue_looks(f, [x['key'] for x in f], out.append, run=fake, home=home / 'none')
        check('looks: over ssh the add runs on the host', any(c.startswith('cd /r && ./run plan add R ') for c in calls), calls)


def cleared():
    """C108b: a look whose finding cleared is dropped, when its run's log was read and no slot has it."""
    import os
    from unittest import mock
    from agent_runner import project_hosts as ph
    with tempfile.TemporaryDirectory() as d:
        home = Path(d)
        plan = home / 'repos' / 'agent-runner' / 'plan'
        plan.mkdir(parents=True)
        (plan / 'TODO.md').write_text('- [ ] **R1** Merge health [mh:a (h):stall]: x\n'
                                      '- [ ] **R2** Merge health [mh:b (h):stall]: x\n'
                                      '- [ ] **R3** Merge health [mh:a (h):repairs]: x\n')
        runner = home / 'repos' / 'agent-runner' / 'run'
        runner.write_text('#!/bin/sh\necho "$3" >> "$PWD/dropped"\n')
        os.chmod(runner, 0o755)
        out = []
        with mock.patch.object(ph, 'load', return_value={}):
            LK.drop_cleared([], {'a (h)': ''}, out.append, home=home, busy=lambda t, tid: tid == 'R3')
        got = (home / 'repos' / 'agent-runner' / 'dropped').read_text().split()
        eq('cleared: read idle run drops; unread host and busy look stay', got, ['R1'])


def busy_remote():
    """T180: the ssh busy check's command runs on a real agent-runner checkout (bash stands in for ssh)."""
    import subprocess
    seen = []

    def run(host, cmd):
        r = subprocess.run(['bash', '-c', cmd], capture_output=True, text=True, timeout=120)
        seen.append(r.stdout.strip() or r.stderr.strip()[-200:])
        return r.stdout
    eq('remote busy: idle task answers "-"', LK._busy(('h', str(ROOT)), 'ZZ999', run), False)
    eq('remote busy: the command ran cleanly', seen, ['-'])


def old_ask_every_run():
    """B1203: each project's run drops its own old merge-health ask, even when another run did the check (the
    stamp is shared, so this run's check is not due): iFizBox kept an ask about lumen in its Needs you."""
    import threading
    dropped = threading.Event()
    saved = TK.drop_old_item, TK.due, TK.AT[0]
    TK.drop_old_item = lambda log=print, root=None: dropped.set() or 'R144'
    TK.due = lambda *a: False
    TK.AT[0] = 0.0
    TK.OLD_DROPPED[0] = False
    try:
        TK.tick(lambda s: None)
        check('old ask: a run whose check is not due still drops its own old ask', dropped.wait(5))
    finally:
        TK.drop_old_item, TK.due, TK.AT[0] = saved


def no_real_plan():
    """B1259: under the tests, a check with no home given reaches no project outside the suite's temp root (a
    suite once dropped R118 from the real plan this way); a fake ssh host is not reached either."""
    import os
    import shutil
    from unittest import mock
    from agent_runner import project_hosts as ph
    from _check import SYS_TMP
    real = Path(tempfile.mkdtemp(prefix='b1259-real-home-', dir=SYS_TMP))  # outside the suite temp root
    try:
        proj = real / 'repos' / 'agent-runner'
        (proj / 'plan').mkdir(parents=True)
        todo = '- [ ] **R9** Merge health [mh:a (h):stall]: x\n'
        (proj / 'plan' / 'TODO.md').write_text(todo)
        (proj / 'run').write_text('#!/bin/sh\necho "$@" >> "$PWD/ran"\n')
        os.chmod(proj / 'run', 0o755)
        calls = []
        hosts = {'agent-runner': {'ssh': 'h', 'path': '/srv/agent-runner'}}
        with mock.patch.dict(os.environ, {'HOME': str(real)}), mock.patch.object(ph, 'load', return_value=hosts):
            LK.drop_cleared([], {'a (h)': ''}, lambda s: None, run=lambda h, c: calls.append(c) or todo,
                            busy=lambda t, tid: False)
            LK.queue_looks([{'key': 'k', 'look': ['R', 'x']}], ['k'], lambda s: None,
                           run=lambda h, c: calls.append(c) or '')
        check('no real plan: the project outside the temp root ran no plan command', not (proj / 'ran').exists())
        eq('no real plan: no ssh host was reached', calls, [])
    finally:
        shutil.rmtree(real, ignore_errors=True)


sys.exit(report([old_ask, looks, cleared, busy_remote, old_ask_every_run, no_real_plan]))
