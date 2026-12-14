#!/usr/bin/env python3
"""B905: a finished task whose merge waits for the restart on changed code is merged by the restarted run, ticked
or not, and holds no files after.

    python3 tests/test_held_restart.py          (a temp repo; seconds)
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from unittest import mock

from _check import eq, report

from agent_runner import loop, loop_upgrade as LU, state as S  # noqa: E402
from agent_runner import state as state_m  # noqa: E402


def test_held_merge_after_restart() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        subprocess.run(['git', 'init', '-q', d], check=True)
        state_m.init(d)
        S.C.notes('x').parent.mkdir(parents=True, exist_ok=True)
        done = []
        with mock.patch.multiple(LU, log=lambda *a: None, git=lambda *a, **k: mock.Mock(stdout='abc'),
                                 stack=mock.Mock(**{'fork.return_value': 'main'})), \
                mock.patch.object(LU.P, 'release', lambda t: False), \
                mock.patch('agent_runner.merge_run.on', lambda: False), \
                mock.patch.object(loop, 'finish', lambda tid, n, sid, branch: done.append((tid, n, sid))):
            before = loop.Run(mock.Mock(), 2, False, 'main', '', 30, 20, 5)
            before.restart_due = True
            before.merge_in('FIX5', 1, 'sid1')
            before.merge_in('GONE', 2, 'sid2')
            eq((done, [m[0] for m in before.held_merges]), ([], ['FIX5', 'GONE']), 'held for the restart')

            # the restart: a new process, which knows only what the note says
            after = loop.Run(mock.Mock(), 2, False, 'main', '', 30, 20, 5)
            with mock.patch.object(LU, 'ahead', lambda b: ['FIX5']):  # GONE merged meanwhile
                held = LU.take_held('main')
            eq(held, [('FIX5', 1, 'sid1')], 'the restarted run finds the held merge, ticked or not')
            for m in held:
                after.merge_in(*m)
            for t in after.merging:
                t.join(10)
            eq(done, [('FIX5', 1, 'sid1')], 'and merges it')
            eq(after.held_merges, [], 'nothing held: its files are free')
            eq(LU.take_held('main'), [], 'the note is read once')

            before.restart_due = False
            LU.start_held(before)
            eq(S.C.notes(LU.HELD_FILE).exists(), False, 'none held: no note')


sys.exit(report([test_held_merge_after_restart]))
