#!/usr/bin/env python3
"""F816a: a task parked for a failed merge (conflict) starts again by itself when main moves, before it asks.

    python3 tests/test_sched_main_moves.py        (no git)
"""
from __future__ import annotations

from types import SimpleNamespace
from unittest import mock

from _check import eq, report

from agent_runner import sched as S  # noqa: E402


def run(reason: str):
    head = ['aaa']
    blocked: list = []
    S.AUTO_RETRIED.clear()
    S.MAIN_SEEN.clear()
    with mock.patch.object(S, 'git', lambda *a: SimpleNamespace(stdout=head[0] + '\n', returncode=0)), \
            mock.patch.object(S, 'log', lambda *a, **k: None), \
            mock.patch.object(S, 'open_tasks', lambda b: {'T1'}), \
            mock.patch.object(S, 'parked_attempts', lambda: {'T1': ['wip/T1', 'wip/T1-2', 'wip/T1-3']}), \
            mock.patch.object(S, 'parked_reasons', lambda t: [f'wip/T1-3: {reason}']), \
            mock.patch.object(S, 'block_parked', lambda t, w, b: blocked.append(t) or True):
        tried = {'T1'}
        out = [S.auto_retry(tried, 'main')]
        head[0] = 'bbb'
        out.append(S.auto_retry(tried, 'main'))
        out.append(S.auto_retry(tried, 'main'))
        out.append(S.auto_retry(tried, 'main'))
    return out, blocked


def test_conflict():
    print('a conflict-parked task at the park limit is retried once per main move, not asked about')
    out, blocked = run('conflict in a.py')
    eq(out[:2], [None, 'T1'], 'first look waits; main moved: it starts again')
    eq(blocked, ['T1'], 'main still: asked about only after the retry')
    eq(out[2], None, 'not twice for one move')


def test_no_move_needed():
    print('a red-gate park at the limit is blocked as before')
    out, blocked = run('tests fail after the merge')
    eq(out[0], None, 'not retried')
    eq(blocked[:1], ['T1'], 'blocked on a person at once')


if __name__ == '__main__':
    raise SystemExit(report([test_conflict, test_no_move_needed]))
