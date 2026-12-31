#!/usr/bin/env python3
"""F910: the waste watcher's tests and tokens spent again, on fixture run.logs made of real run.log lines (rycs,
2026-12-30)."""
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
from agent_runner import merge_health as MH, waste_work as W  # noqa: E402

NOW = dt.datetime(2026, 12, 31, 11, 0, 0).timestamp()
AHEAD = '{}: its gate failed on {}, not yet passed; it keeps its place and is tested again without any of them that fails'


def log(lines: list[tuple[str, str]]) -> str:
    return ''.join(f'=== {t} {m}\n' for t, m in lines)


def stack_storm() -> list[tuple[str, str]]:
    """A 36-deep stack failing behind its head, one line a second, as on 12-30 00:54."""
    ids = ['B1286', 'B1302', 'V133', 'B1298', 'B1289a', 'B1293'] + [f'F9{i:02d}' for i in range(30)]
    out = [('2026-12-30T12:54:40', 'B1286: the gate tests what changed since 0e99d8a55 ([run] test_since replaces '
            '[run] test here: it runs the checks it names)')]
    for i in range(1, 36):
        out.append((f'2026-12-30T12:{54 + (50 + i) // 60}:{(50 + i) % 60:02d}', AHEAD.format(ids[i], ', '.join(ids[:i]))))
    out += [('2026-12-30T13:00:52', 'B1286: its gate failed; out of the queue for a repair, the others go on'),
            ('2026-12-30T13:01:19', 'B1286: the merge fails the gate — handing it to a repair session')]
    return out


def healthy() -> list[tuple[str, str]]:
    out = []
    for i, tid in enumerate(['B1300', 'T270', 'F871a']):
        h = 12 + i
        out += [(f'2026-12-30T{h}:00:19', f'{tid}: the gate tests what changed since 0e99d8a55 ([run] test_since '
                 'replaces [run] test here: it runs the checks it names)'),
                (f'2026-12-30T{h}:12:19', f'{tid}: merged, ticked'),
                (f'2026-12-30T{h}:12:20', f'{tid}: landed on main'),
                (f'2026-12-30T{h}:12:21', f'{tid}: pushed main -> origin'),
                (f'2026-12-30T{h}:13:00', f'slot 1: {tid} exited (3 min, 15 calls, context 13k first, 37k peak)')]
    return out


def t_healthy():
    s, found = W.check('r', log(healthy()), NOW)
    _check.eq(s['landed'], 3, 'one landing per task though it logs merged, landed and pushed')
    _check.eq(s['gates'], 3, 'one gate per landing')
    _check.check(abs(s['minutes_per_landing'] - 12) < 0.1, 'gate minutes per landing from start to merged',
                 s['minutes_per_landing'])
    _check.eq(found, [], 'a healthy day finds nothing')


def t_stack():
    s, found = W.check('r', log(healthy() + stack_storm()), NOW)
    _check.eq(s['ahead'], 35, 'every failed-ahead line counted')
    _check.check(s['ahead_fast'] >= 30, 'lines a second apart failed at once, before any test ran', s['ahead_fast'])
    _check.eq(s['deepest'], 36, 'the deepest stack')
    _check.eq(s['own_fail'], 1, 'the head failed its own gate once')
    keys = [f['key'] for f in found]
    _check.check('ww:r:stack' in keys, 'a deep stack offers to test fewer entries ahead', keys)
    f = next(f for f in found if f['key'] == 'ww:r:stack')
    _check.check('gates_max' in f['task'][1] and f['option'].startswith('Test fewer entries ahead'),
                 'the one-tap choice queues the cap', f)
    _check.check(f['look'][0] == 'R' and 'look' in f and 'change' in f, 'merge_health finding shape', f)


def t_old_and_future_lines_left_out():
    old = [('2026-12-29T09:00:00', AHEAD.format('X1', 'Y1'))] * 40
    late = [('2026-12-31T12:00:00', AHEAD.format('X1', 'Y1'))] * 40
    s, _ = W.check('r', log(old + healthy() + late), NOW)
    _check.eq(s['ahead'], 0, 'only the day before now is read')


def t_suite_repairs_and_restarts():
    lines = healthy()
    for i in range(3):
        lines.append((f'2026-12-30T16:0{i}:00', f'F865a: tests/test_red_queue.py failed in the gate and passed alone; '
                      'a flake, the task keeps its place'))
    for i in range(3):
        lines.append((f'2026-12-30T17:0{i}:00', 'B1286: the repair session committed nothing and gave no FLAKE:/MAIN: '
                      'line; the gate runs once more'))
        lines.append((f'2026-12-30T17:1{i}:00', 'B1286: the merge fails the gate — handing it to a repair session'))
    for i in range(3):
        lines.append((f'2026-12-30T18:0{i}:00', f'slot 2: F888 (Follow-ups; agent_runner/merge_run.py)'))
    lines.append(('2026-12-30T18:30:00', 'F888: no commits — nothing to merge'))
    for i in range(3):
        lines.append((f'2026-12-30T19:0{i}:00', f'slot 3: B13{i} exited (40 min, 300 calls, context 20k first, 120k peak)'))
    s, found = W.check('r', log(lines), NOW)
    keys = [f['key'] for f in found]
    _check.check('ww:r:suite:tests/test_red_queue.py' in keys, 'a suite failing in 3 gates: fix it first', keys)
    _check.check('ww:r:empty-repairs' in keys, 'empty repairs: rerun a failed gate once', keys)
    _check.check('ww:r:again:B1286' in keys, 'a task repaired 3 times: split or stop it', keys)
    _check.check('ww:r:big-peak' in keys, 'sessions with a large context', keys)
    _check.eq(s['no_commit'], ['F888'], 'a task with no commits')


def t_restart():
    start = 'B1293: the gate tests what changed since 0e99d8a55 ([run] test_since replaces [run] test here: it runs the checks it names)'
    s, _ = W.check('r', log([('2026-12-30T12:00:00', start), ('2026-12-30T12:05:00', start)]), NOW)
    _check.eq(s['restarted'], 1, 'a second start with no result between is a restarted gate')


def t_rapid():
    lines = [('2026-12-30T12:00:00', 'B1: [run] merge_test is off (rapid mode): the merge runs no test gate (F906)'),
             ('2026-12-30T12:00:05', 'B1: merged, ticked')]
    s, found = W.check('r', log(lines), NOW)
    _check.eq((s['landed'], s['rapid'], s['gates'], s['gates_per_landing']), (1, 1, 0, 0.0), 'rapid: a landing with no gate')


def t_tokens():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 's.jsonl'
        rows = [{'type': 'user', 'message': {'content': 'Your task is F888: do it'}}]
        rows += [{'type': 'assistant', 'message': {'usage': {'input_tokens': 10, 'cache_read_input_tokens': 160_000,
                                                             'output_tokens': 5}}}] * 12
        p.write_text('\n'.join(json.dumps(r) for r in rows) + '\nnot json\n')
        rec = W.session(p)
        _check.eq((rec['task'], rec['turns'], rec['big_turns']), ('F888', 12, 12), 'a transcript read')
        tok = W.tokens([rec] * 3, ['F888'])
        _check.eq(tok['lost_sessions'], 3, 'sessions of a task with no commit')
        found = W.findings('r', W.stats([], NOW), tok)
        keys = [f['key'] for f in found]
        _check.check('ww:r:no-commit' in keys and 'ww:r:big-context' in keys, 'token findings', keys)


def t_merge_health_carries_them():
    stats, found = MH.check({'r (host)': log(healthy() + stack_storm())}, NOW, held={})
    _check.check(any(f['key'] == 'ww:r (host):stack' for f in found), 'merge health files the waste finding too',
                 [f['key'] for f in found])
    _check.check('waste' in stats['r (host)'], 'merge health keeps the waste numbers')


sys.exit(report([t_healthy, t_stack, t_old_and_future_lines_left_out, t_suite_repairs_and_restarts, t_restart,
                 t_rapid, t_tokens, t_merge_health_carries_them]))
