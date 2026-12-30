#!/usr/bin/env python3
"""Run.reap and Run.fill (C120, split from test_loop.py): an ended session is merged, parked or queued to resume;
a free slot takes the next task.

    python3 tests/test_loop_slots.py          (a temp repo, under a second)
"""
from __future__ import annotations

import datetime as dt
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

from _check import check, eq, report

from agent_runner import loop  # noqa: E402
from agent_runner import state as state_m  # noqa: E402
from test_loop import make, new_run, stubs  # noqa: E402


def test_reap():
    print('Run.reap: an ended session is merged and its slot rests; a cut-off one is queued to resume')
    said: list = []
    run = new_run()
    run.procs[1], run.running[1] = (111, 'sid1', 0), ('T1', '', set(), set())
    with ExitStack() as st:
        st.enter_context(mock.patch.object(loop.plat, 'alive', lambda pid: False))
        m = stubs(st, said)
        before = dt.datetime.now()
        eq(run.reap(1), False, 'an ended session: the slot goes on to the next steps')
        check(1 not in run.procs and 1 not in run.running, 'the slot is free')
        eq(run.tried, {'T1'}, 'its task counts as tried')
        eq(len(run.merging), 1, 'its merge thread is kept')
        run.merging[0].join(5)
        eq(m['finish'].call_args.args, ('T1', 1, 'sid1', 'main'), 'the merge finishes that task')
        check(run.free_at[1] >= before + dt.timedelta(seconds=5), 'the slot rests for the pause')
        eq(run.reap(1), False, 'a free slot: nothing to reap')
    run = new_run()
    run.procs[2], run.running[2] = (222, 'sid2', 0), ('T2', '', set(), set())
    with ExitStack() as st:
        st.enter_context(mock.patch.object(loop.plat, 'alive', lambda pid: False))
        m = stubs(st, said, cut_off='usage limit')
        eq(run.reap(2), True, 'cut off: nothing more for this slot this tick')
        eq(m['queue_resume'].call_args.args, ('T2', 2, 'sid2', 'usage limit'), 'it resumes in its slot')
        check(not run.merging and not run.tried, 'neither merged nor tried')



def test_reap_finish_and_ask():
    print('Run.reap (F102): a finish logs its summary and merges; an ask parks the task instead of merging it')
    said: list = []
    run = new_run()
    run.procs[1], run.running[1] = (111, 'sid1', 0), ('T1', '', set(), set())
    with ExitStack() as st:
        st.enter_context(mock.patch.object(loop.plat, 'alive', lambda pid: False))
        m = stubs(st, said, take_end={'how': 'finish', 'tid': 'T1', 'text': 'the parser reads lists'},
                  park_asked=True)
        eq(run.reap(1), False, 'finished: the slot goes on')
        run.merging[0].join(5)
        check(any('T1 finished: the parser reads lists' in s for s in said), 'the summary is in the run log', said)
        check(m['finish'].called and not m['park_asked'].called, 'and it merges as any ended session')
    run = new_run()
    run.procs[1], run.running[1] = (111, 'sid1', 0), ('T1', '', set(), set())
    with ExitStack() as st:
        st.enter_context(mock.patch.object(loop.plat, 'alive', lambda pid: False))
        m = stubs(st, said, take_end={'how': 'ask', 'tid': 'T1', 'text': 'plain or coloured?'}, park_asked=True,
                  cut_off='usage limit')
        eq(run.reap(1), False, 'asked: the slot is free')
        eq(m['park_asked'].call_args.args, (1, 'T1', 'sid1', 'plain or coloured?', 'main'), 'the task is parked')
        check(not run.merging and not m['queue_resume'].called, 'neither merged nor queued to resume')
        eq(run.tried, {'T1'}, 'and no other slot starts it this run')
    run = new_run()
    run.procs[1], run.running[1] = (111, 'sid1', 0), ('T1', '', set(), set())
    with ExitStack() as st:  # F168
        st.enter_context(mock.patch.object(loop.plat, 'alive', lambda pid: False))
        m = stubs(st, said, take_end={'how': 'wait', 'tid': 'T1', 'text': 'phone'}, cut_off='usage limit')
        park = st.enter_context(mock.patch.object(loop.shared_tools, 'park', mock.Mock(return_value=True)))
        eq((run.reap(1), park.call_args.args), (False, (1, 'T1', 'sid1', 'phone')), 'waits for a tool: the slot is free')
        check(not run.merging and not m['queue_resume'].called and not run.tried,
              'neither merged, queued nor tried: it goes on by itself')


def test_fill():
    print('Run.fill: the free slot takes the next task; a start that fails is tried again after the pause')
    said: list = []
    task = ('T1', 'the parser', set(), set())
    run = new_run()
    with ExitStack() as st:
        stubs(st, said, pick=task, start=(5, 'sid', 0))
        run.idle_said = True
        run.fill(1)
        eq(run.procs.get(1), (5, 'sid', 0), 'started')
        eq(run.running.get(1), task, 'with its task')
        check(not run.idle_said and any('run busy' in s for s in said), 'the idle run says it is busy')
    run = new_run()
    with ExitStack() as st:
        st.enter_context(mock.patch.object(loop.plansync, 'release', lambda *a: None))
        stubs(st, said, pick=task, start=None)
        run.fill(1)
        eq(run.failed_starts, {'T1': 1}, 'the failed start is counted')
        check(1 not in run.procs and run.free_at[1] > dt.datetime.now(), 'the slot waits before trying again')
        check('T1' not in run.tried, 'not tried yet')
    run = new_run()
    with ExitStack() as st:
        m = stubs(st, said, pick=task, start=(5, 'sid', 0), stopping=True)
        run.fill(1)
        check(not run.procs and not m['pick'].called, 'a stop starts nothing')



def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        state_m.init(make(Path(t)))
        return report([test_reap, test_reap_finish_and_ask, test_fill])


if __name__ == '__main__':
    sys.exit(main())
