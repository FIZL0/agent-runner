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


def test_real_git():
    """T173: F816a against a real repo: a real merge conflict parks the task, a real commit moves main."""
    import subprocess
    import tempfile
    from pathlib import Path
    print('a real conflict, then a real commit on main: the task starts again once, then is asked about')
    with tempfile.TemporaryDirectory() as td:
        r = Path(td)

        def g(*a):
            return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=r,
                                  capture_output=True, text=True)
        g('init', '-q', '-b', 'main')
        (r / 'a.py').write_text('x = 1\n')
        g('add', '.')
        g('commit', '-qm', 'base')
        g('checkout', '-qb', 'wip/T1-3')
        (r / 'a.py').write_text('x = 2\n')
        g('commit', '-qam', 'task')
        g('checkout', '-q', 'main')
        (r / 'a.py').write_text('x = 3\n')
        g('commit', '-qam', 'main edit')
        m = g('merge', '--no-ff', 'wip/T1-3')
        eq(m.returncode != 0, True, 'the merge really conflicts')
        reason = 'wip/T1-3: ' + (m.stdout + m.stderr).strip().splitlines()[-2:][0]
        g('merge', '--abort')
        eq('conflict' in reason.lower(), True, f'git names the conflict ({reason})')
        blocked: list = []
        S.AUTO_RETRIED.clear()
        S.MAIN_SEEN.clear()
        real = lambda *a, **k: subprocess.run(['git', *a], cwd=r, capture_output=True, text=True)
        with mock.patch.object(S, 'git', real), \
                mock.patch.object(S, 'log', lambda *a, **k: None), \
                mock.patch.object(S, 'open_tasks', lambda b: {'T1'}), \
                mock.patch.object(S, 'parked_attempts', lambda: {'T1': ['wip/T1', 'wip/T1-2', 'wip/T1-3']}), \
                mock.patch.object(S, 'parked_reasons', lambda t: [reason]), \
                mock.patch.object(S, 'block_parked', lambda t, w, b: blocked.append(t) or True):
            tried = {'T1'}
            eq(S.auto_retry(tried, 'main'), None, 'first look records main and waits a turn')
            eq(S.auto_retry(tried, 'main'), None, 'main still: no retry')
            eq(blocked, ['T1'], 'main still after the wait: asked about')
            blocked.clear()
            tried = {'T1'}
            (r / 'b.py').write_text('y = 1\n')
            g('add', 'b.py')
            g('commit', '-qm', 'main moves')
            eq(S.auto_retry(tried, 'main'), 'T1', 'main moved: it starts again by itself')
            eq(S.auto_retry(tried, 'main'), None, 'not twice for one move')


if __name__ == '__main__':
    raise SystemExit(report([test_conflict, test_no_move_needed, test_real_git]))
