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
from agent_runner import merge_health as MH, merge_health_looks as LK, merge_health_runs as RN, merge_health_tick as TK  # noqa: E402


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
    ok = MH.findings('slow', s, [{'kind': 'waited', 'secs': 600}])
    check('slow, healthy machine: still gates_max = 3', any(x['key'].endswith('slow-gates1') for x in ok), ok)
    short = MH.findings('slow', s, [{'kind': 'memory', 'secs': 1800, 'project': 'p'}, {'kind': 'swap'}])
    check('slow, short machine: no raise of gates_max', not any('gates_max = 3' in ' '.join(x['task'] or [])
                                                                  for x in short), short)
    check('slow, short machine: fewer slots', any(x['key'].endswith('slow-short') and 'slots' in x['change']
                                                  for x in short), short)
    _, f2 = MH.check({'slow (m)': SLOW}, NOW, held={'slow (m)': [{'kind': 'guard_kill'}]})
    check('check: held per run reaches findings', any(x['key'].endswith('slow-short') for x in f2), f2)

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

    held = log((0, 'run started'), (10, 'L1: finished; in the merge queue (1 of 1)'),
               (12, 'L1: the gate tests what changed since abc ([run] test_since)'),
               (20, 'a merge-queue repair waits for the usage limits to reset'))
    eq('B1200: an entry waiting on the usage limits is not waiting', MH.stats(MH.parse(held), NOW)['waiting'], [])
    later = held + '\n' + log((400, 'L1: the repair session committed a fix'))
    eq('B1200: once the queue moves again the wait counts', [t for t, _ in MH.stats(MH.parse(later), NOW)['waiting']], ['L1'])

    eq('every: 6h, 30m, 0', (TK.every('6h'), TK.every('30m'), TK.every('0'), TK.every(None)), (21600, 1800, 0, 21600))

    with tempfile.TemporaryDirectory() as d:
        stamp = Path(d) / 'merge_health.json'
        filed, published = [], []
        logs = {'healthy (here)': HEALTHY, 'slow (ryha)': SLOW, 'stall (here)': STALL}
        rec = TK.run_check(stamp, log=lambda s: None, logs=logs, now=NOW,
                           publish=lambda tid, src: published.append((tid, src.read_text())) or (src, 'https://x/p'),
                           old_item=lambda log: filed.append('old'))
        eq('check: one page, under merge-health', [p[0] for p in published], ['merge-health'])
        check('check: the page names each run', all(n in published[0][1] for n in ('healthy', 'slow', 'stall')))
        eq('check: the old question is looked for, no item is stamped', (filed, 'item' in json.loads(stamp.read_text())), (['old'], False))
        check('check: nothing ever writes DECIDE', not hasattr(MH, 'question') and not hasattr(MH, 'file_item'))
        check('check: not due again at once', not TK.due(stamp, 6 * 3600, NOW + 60))
        check('check: due after the period', TK.due(stamp, 6 * 3600, NOW + 6 * 3600))
        filed.clear()
        TK.run_check(stamp, log=lambda s: None, logs={'healthy (here)': HEALTHY}, now=NOW,
                     publish=lambda tid, src: (src, ''), old_item=None)
        check('check: rec counts', rec['found'] >= 3, rec)

    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'repos' / 'p1' / '.runner').mkdir(parents=True)
        (Path(d) / 'repos' / 'p1' / '.runner' / 'run.log').write_text(HEALTHY)
        eq('local logs: found under ~/repos', list(RN.local_logs(Path(d))), ['p1'])
    got = RN.remote_logs('h', ['/r/a', '/r/b'], lambda h, s: '@@@ /r/a\n=== x\n@@@ /r/b\n')
    eq('remote logs: split by marker, empty ones left out', got, {'/r/a': '=== x'})

    def sh(_h, script):  # like hosts.ssh_run: a nonzero exit raises
        import subprocess
        r = subprocess.run(['sh', '-c', script], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f'exit {r.returncode}')
        return r.stdout
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'a' / '.runner').mkdir(parents=True)
        (Path(d) / 'a' / '.runner' / 'run.log').write_text('=== x\n')
        got = RN.remote_logs('h', [f'{d}/a', f'{d}/missing'], sh)
        eq('remote logs (B1307): a missing last run.log keeps the others', got, {f'{d}/a': '=== x'})

    plan = ('- [ ] **T1** other\n- [~] **R33** (follow-up, low) Merge health: answer which recommended change to queue '
            '(the run filed this) | files: plan/merge-health.md BLOCKED: DECIDE: x\n')
    eq('open item: an open Merge health item is found (T103)', LK.open_item(plan), 'R33')
    eq('open item: a ticked one is not', LK.open_item(plan.replace('[~]', '[x]')), '')

    held_text = '\n'.join([json.dumps({'t': NOW - 60, 'kind': 'guard_kill'}), 'junk',
                           json.dumps({'t': NOW - 9 * 3600, 'kind': 'swap'})])
    got = MH.remote_held('h', lambda h, c: held_text, NOW)
    eq('remote held (T276): recent records only', got, [{'t': NOW - 60, 'kind': 'guard_kill'}])
    eq('remote held (T276): a host with no log gives none', MH.remote_held('h', lambda h, c: '', NOW), [])

    def down(h, c):
        raise OSError('down')
    eq('remote held (T276): a host down gives none', MH.remote_held('h', down, NOW), [])
    _, f3 = MH.check({'slow (other)': SLOW}, NOW, held={'slow (other)': got})
    check('remote held (T276): a remote run short of memory gets fewer slots',
          any(x['key'].endswith('slow-short') for x in f3), f3)




sys.exit(report([run]))
