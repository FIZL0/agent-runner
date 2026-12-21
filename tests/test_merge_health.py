#!/usr/bin/env python3
"""F768: the merge health watcher on fixture run.logs: a slow queue, a missed test, a stall, a healthy run."""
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
from agent_runner import merge_health as MH  # noqa: E402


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


def run() -> None:
    s = MH.stats(MH.parse(HEALTHY), NOW)
    eq('healthy: one landed, 7 min', (s['landed'], round(s['wait_median'] / 60)), (1, 7))
    eq('healthy: one gate of 6 min', (s['gates'], round(s['gate_minutes'])), (1, 6))
    eq('healthy: no findings', MH.findings('h', s), [])

    s = MH.stats(MH.parse(SLOW), NOW)
    f = MH.findings('slow', s)
    eq('slow: four landed, one gate at a time', (s['landed'], s['gates_at_once']), (4, 1))
    check('slow: worst wait over 3 h', s['wait_worst'] > 3 * 3600)
    check('slow: recommends gates_max', any('gates_max' in x['change'] and x['task'] for x in f), f)

    s = MH.stats(MH.parse(MISSED), NOW)
    f = MH.findings('missed', s)
    eq('missed: one missed test, two flakes', (len(s['missed']), len(s['flakes'])), (1, 2))
    check('missed: recommends full_gate_every', any('full_gate_every' in x['change'] for x in f), f)
    check('missed: flakes give a T task', any(x['task'] and x['task'][0] == 'T' for x in f), f)

    s = MH.stats(MH.parse(STALL), NOW)
    f = MH.findings('stall', s)
    eq('stall: the run crashed, X1 waits', (s['life'], [t for t, _ in s['waiting']]), ('crashed', ['X1']))
    check('stall: a crash bug is recommended', any(x['task'] and x['task'][0] == 'B' for x in f), f)
    check('stall: start it again is an option with no task', any(x['task'] is None for x in f), f)
    eq('stall: the open gate counts until the crash', s['gates'], 1)
    keys = [x['key'] for x in f]
    check('stall: every finding has a stable key and a look', len(set(keys)) == len(keys) and all(
        k.startswith('mh:stall:') and x['look'][0] == 'R' and k in x['look'][1] and 'DECIDE' not in x['look'][1]
        for k, x in zip(keys, f)), f)
    check('stall: start again has a look too', any(x['task'] is None and x['look'] for x in f), f)

    s = MH.stats(MH.parse(WAIT), NOW)
    eq('wait: only the entry over an hour waits', [t for t, _ in s['waiting']], ['W1', 'W2'][:1 + (NOW - (T0 + dt.timedelta(minutes=500)).timestamp() > 3600)])
    check('wait: a look into the wait is recommended', any(x['task'] and x['task'][0] == 'R' for x in MH.findings('w', s)))

    eq('every: 6h, 30m, 0', (MH.every('6h'), MH.every('30m'), MH.every('0'), MH.every(None)), (21600, 1800, 0, 21600))

    with tempfile.TemporaryDirectory() as d:
        stamp = Path(d) / 'merge_health.json'
        filed, published = [], []
        logs = {'healthy (here)': HEALTHY, 'slow (ryha)': SLOW, 'stall (here)': STALL}
        rec = MH.run_check(stamp, log=lambda s: None, logs=logs, now=NOW,
                           publish=lambda tid, src: published.append((tid, src.read_text())) or (src, 'https://x/p'),
                           file=lambda found, link: filed.append((found, link)) or 'R9')
        eq('check: one page, under merge-health', [p[0] for p in published], ['merge-health'])
        check('check: the page names each run', all(n in published[0][1] for n in ('healthy', 'slow', 'stall')))
        eq('check: one Needs you item with the link', (len(filed), filed[0][1]), (1, 'https://x/p'))
        eq('check: the stamp keeps the item', json.loads(stamp.read_text())['item'], 'R9')
        check('check: not due again at once', not MH.due(stamp, 6 * 3600, NOW + 60))
        check('check: due after the period', MH.due(stamp, 6 * 3600, NOW + 6 * 3600))
        filed.clear()
        MH.run_check(stamp, log=lambda s: None, logs={'healthy (here)': HEALTHY}, now=NOW,
                     publish=lambda tid, src: (src, ''), file=lambda found, link: filed.append(1) or 'R10')
        eq('check: nothing off, no item', filed, [])
        check('check: rec counts', rec['found'] >= 3, rec)

    q = MH.question([{'run': 'a', 'option': 'Raise gates_max to 3 on a'}], 'https://x/p')
    check('question: options as buttons, the link last',
          q.startswith('DECIDE: ') and '[Raise gates_max to 3 on a / Change nothing] https://x/p' in q, q)
    stored, blocked = {}, []
    tid = MH.file_item([{'run': 'a', 'option': 'Raise gates_max to 3 on a', 'task': ['C', 'x', '--files', 'runner.toml']},
                        {'run': 'a', 'option': 'Start the run on a again', 'task': None}], 'L',
                       add=lambda args: 'R7', block=lambda t, why, after=None: blocked.append((t, why, after)),
                       store=lambda q, opts, name: stored.update(q=q, opts=opts, name=name))
    eq('file: the task is blocked on the DECIDE, waiting on no task', (tid, blocked[0][0], blocked[0][2]), ('R7', 'R7', []))
    eq('file: option tasks stored by option', stored['opts'],
       {'Raise gates_max to 3 on a': [['C', 'x', '--files', 'runner.toml']], 'Start the run on a again': []})
    check('file: the stored question is the shown one without its bracket', blocked[0][1].startswith('DECIDE: ' + stored['q']))

    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'repos' / 'p1' / '.runner').mkdir(parents=True)
        (Path(d) / 'repos' / 'p1' / '.runner' / 'run.log').write_text(HEALTHY)
        eq('local logs: found under ~/repos', list(MH.local_logs(Path(d))), ['p1'])
    got = MH.remote_logs('h', ['/r/a', '/r/b'], lambda h, s: '@@@ /r/a\n=== x\n@@@ /r/b\n')
    eq('remote logs: split by marker, empty ones left out', got, {'/r/a': '=== x'})

    plan = ('- [ ] **T1** other\n- [~] **R33** (follow-up, low) Merge health: answer which recommended change to queue '
            '(the run filed this) | files: plan/merge-health.md BLOCKED: DECIDE: x\n')
    eq('open item: an open Merge health item is found (T103)', MH.open_item(plan), 'R33')
    eq('open item: a ticked one is not', MH.open_item(plan.replace('[~]', '[x]')), '')


def committed():
    """B1157: file_item in a main checkout leaves no uncommitted plan edit (it held every merge)."""
    import os
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        g = lambda *a: subprocess.run(['git', *a], cwd=root, capture_output=True, text=True)
        g('init', '-q')
        g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'start')
        g('config', 'user.name', 't')
        g('config', 'user.email', 't@t')
        cwd = os.getcwd()
        try:
            os.chdir(root)
            tid = MH.file_item([{'run': 'a', 'option': 'Raise gates_max', 'task': None}], 'L',
                               store=lambda q, opts, name: None)
        finally:
            os.chdir(cwd)
        check('file (real repo): a task was filed', bool(tid), tid)
        check('file (real repo): it is blocked', 'BLOCKED: DECIDE' in (root / 'plan/TODO.md').read_text(), tid)
        st = g('status', '--porcelain', '--', 'plan').stdout
        eq('file (real repo): git status is clean after (B1157)', st, '')


def looks():
    """C108a: a finding queues its look only when two checks in a row have it."""
    import os
    import subprocess
    from unittest import mock
    from agent_runner import project_hosts as ph
    logs = {'stall (here)': STALL}
    pub = lambda tid, src: (src, '')
    nofile = lambda found, link: ''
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
            go = lambda n: MH.run_check(stamp, log=out.append, logs=logs, now=NOW + n, publish=pub, file=nofile, home=home)
            r1 = go(0)
            eq('looks: seen once queues nothing', (plan / 'TODO.md').read_text().count('[mh:'), 0)
            check('looks: pending, due after 30 min', r1['pending'] and MH.due(stamp, 6 * 3600, NOW + 1800)
                  and not MH.due(stamp, 6 * 3600, NOW + 600))
            go(1800)
            n = (plan / 'TODO.md').read_text().count('[mh:')
            check('looks: seen twice queues the look', n >= 1, n)
            go(3600)
            eq('looks: a third check adds none', (plan / 'TODO.md').read_text().count('[mh:'), n)
            out.clear()
            MH.queue_looks(MH.check(logs, NOW)[1], ['x'], out.append, home=home / 'none')
            eq('looks: no agent-runner project, no key seen: nothing', out, [])
            f = MH.check(logs, NOW)[1]
            MH.queue_looks(f, [x['key'] for x in f], out.append, home=home / 'none')
            check('looks: no agent-runner project gives a log line', any('no agent-runner project' in x for x in out), out)
        remote, calls = {'/r/plan/TODO.md': ''}, []
        def fake(h, script):
            calls.append(script)
            return '' if 'plan add' in script else remote['/r/plan/TODO.md']
        with mock.patch.object(ph, 'load', return_value={'agent-runner': {'ssh': 'hh', 'path': '/r'}}):
            MH.queue_looks(f, [x['key'] for x in f], out.append, run=fake, home=home / 'none')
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
            MH.drop_cleared([], {'a (h)': ''}, out.append, home=home, busy=lambda t, tid: tid == 'R3')
        got = (home / 'repos' / 'agent-runner' / 'dropped').read_text().split()
        eq('cleared: read idle run drops; unread host and busy look stay', got, ['R1'])


sys.exit(report([run, committed, looks, cleared]))
