#!/usr/bin/env python3
"""The parallel loop's Run object (C9): its state lives on the object and each loop step is a method, each
checked here on its own with the run's collaborators stubbed. The whole loop runs end to end in test_runner.

    python3 tests/test_loop.py          (a temp repo, under a second)
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

from _check import check, eq, git, report

from agent_runner import loop  # noqa: E402
from agent_runner import loop_after, loop_fill, loop_reap, loop_requests, loop_sweep, loop_upgrade, loop_watch  # noqa: E402
from agent_runner import teardown  # noqa: E402
from agent_runner import state as state_m  # noqa: E402


def make(tmp: Path) -> Path:
    repo = tmp / 'proj'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'a.py').write_text('# a\n')
    (repo / '.gitignore').write_text('.runner/\n')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo


def new_run(slots: int = 2, once: bool = False) -> loop.Run:
    return loop.Run(argparse.Namespace(force=False), slots, once, 'main', 'm', 30, 600, 5)


def stubs(st: ExitStack, said: list, **over) -> dict:
    """Stub the loop module's collaborators; returns the mocks by name."""
    names = dict(log=lambda msg, *kind, **fields: said.append(msg), end_orphans=None, last_words=None, drop_session_tmp=None, git=None,
                 save_leftovers=False, not_attempt=False, cut_off=None, stats='1 min', resumes=0,
                 queue_resume=None, finish=None, stopping=False, forced=False, pick=None, start=None,
                 capped=None, backlog_slots=2, api_down=False, low_disk=False, power_due=False, shut_down=False,
                 idle_line='run idle', clear_stop=None, rc_sweep_stop=None, stopped_by='test', take_end={},
                 park_asked=False)
    names.update(over)
    got = {}
    for k, v in names.items():
        m = v if callable(v) and not isinstance(v, mock.Mock) else mock.Mock(return_value=v)
        for mod in (loop, loop_requests, loop_watch, loop_after, loop_sweep, loop_upgrade, loop_fill, loop_reap):  # C51: each module that holds the name
            if hasattr(mod, k):
                mp = st.enter_context(mock.patch.object(mod, k, m))
        got[k] = m
    from agent_runner import machine_budget as MB  # F859: the real machine's pressure and runs are not this test's
    st.enter_context(mock.patch.object(MB, 'hold', lambda *a, **k: False))
    st.enter_context(mock.patch.object(MB, 'note', lambda *a, **k: None))
    st.enter_context(mock.patch.object(loop, 'backend', lambda: argparse.Namespace(report_exit=False)))
    return got


def test_budget_dir_is_temp_t238():
    """T238: a loop under test writes its machine-budget notes to a temp folder, never ~/.cache."""
    from agent_runner import machine_budget
    d = machine_budget.budget_dir().resolve()
    check(not str(d).startswith(str((Path.home() / '.cache').resolve())), 'budget dir is not under ~/.cache')
    check(str(d).startswith(str(Path(tempfile.gettempdir()).resolve())) or 'agent-runner-test-cache-' in str(d),
          'budget dir is under the temp folder')


def test_state():
    print('Run: the loop state is the object\'s, one slot free per count')
    run = new_run(3)
    for k in ('procs', 'running', 'tried', 'closed', 'free_at', 'merging', 'stall_said',
              'failed_starts', 'foreign', 'waiting'):
        check(hasattr(run, k), f'{k} is on the run')
    eq(sorted(run.free_at), [1, 2, 3], 'a free_at per slot')
    check(not run.idle_said and not run.cap_said and run.held_said == 3, 'nothing said yet')
    for step in ('open', 'tick', 'top', 'slot', 'reap', 'watch_stall', 'held',
                 'resume_queued', 'fill', 'after', 'end'):
        check(callable(getattr(run, step, None)), f'step {step} is a method')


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


def test_answered_ask_and_tell():
    print('B767: the loop tries a task answered before its block again, and keeps a tell no slot could take')
    said: list = []
    run = new_run()
    run.tried = {'T1', 'T2'}
    with ExitStack() as st:
        stubs(st, said, block_asks=lambda branch, tried: tried.discard('T1'), watch_ci=None, watch_issues=None, stopping=True,
              keep_claims=None, take_keys=None, queued={})
        st.enter_context(mock.patch.object(loop.undo, 'tick', mock.Mock()))
        run.after()
    eq(run.tried, {'T2'}, 'answered: back in the pool')
    with ExitStack() as st:
        m = stubs(st, said, tell_requests={'T9': {'how': 'tell', 'text': 'use red'}}, tell_answer=None)
        st.enter_context(mock.patch.object(loop, 'MUX', argparse.Namespace(typed=False)))
        st.enter_context(mock.patch('agent_runner.asks.log', said.append))
        loop.tells({}, {})
    eq(m['tell_answer'].call_args.args[:2], ('T9', False), 'told false')
    check('T9: not told: use red' in said, 'its words are in the run log', said)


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


def test_end():
    print('Run.end: idle is said once; `once` ends; a drained stop ends the run')
    said: list = []
    run = new_run()
    with ExitStack() as st:
        stubs(st, said)
        eq(run.end(), None, 'idle: the run goes on')
        check(run.idle_said and said.count('run idle') == 1, 'and says so', said)
        eq(run.end(), None, 'still idle')
        eq(said.count('run idle'), 1, 'said once')
    with ExitStack() as st:
        stubs(st, said)
        eq(new_run(once=True).end(), 0, '`once` with nothing to start ends')
    with ExitStack() as st:
        m = stubs(st, said, stopping=True)
        st.enter_context(mock.patch.object(loop, 'POWER', ''))
        eq(new_run().end(), 0, 'a stop with nothing running or merging ends the run')
        check(m['clear_stop'].called and m['rc_sweep_stop'].called, 'clearing the stop and the feed')
        busy = new_run()
        busy.procs[1] = (1, 's', 0)
        eq(busy.end(), None, 'a stop waits for the running sessions')


def test_stop_now_tick():
    print('B827: a stop now, asked before the tick or by a key in it, is the whole tick')
    for asked in ([True, True], [False, True]):
        run, said, looks = new_run(), [], iter(asked)
        with ExitStack() as st:
            stubs(st, said, take_keys=None, forced=lambda: next(looks))
            top = st.enter_context(mock.patch.object(loop.Run, 'top'))
            fill = st.enter_context(mock.patch.object(loop.Run, 'slot'))
            st.enter_context(mock.patch.object(loop.stop_now, 'stop', lambda r: 0))
            eq((run.tick(), top.called, fill.called), (0, not asked[0], False), 'the run stops, no slot is filled')


def test_stop_ends_own_b144():
    print('B144: `run stopped` is said only once the board, control server and page are gone; a start right '
          'after a stop waits for that run to end')
    import subprocess
    said: list = []
    order: list = []
    board = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
    try:
        state_m.C.notes('board.live').write_text(str(board.pid))
        page = mock.Mock(stop=lambda: order.append('page'))
        loop.PAGE[:] = [page]
        with ExitStack() as st:
            stubs(st, said, stopping=True, rc_sweep_stop=lambda: order.append('remote'),
                  log=lambda msg, *a, **k: order.append(msg))
            st.enter_context(mock.patch.object(loop, 'POWER', ''))
            st.enter_context(mock.patch.object(teardown, 'kept_page', lambda say: False))  # the handover: test_page_only
            st.enter_context(mock.patch.object(loop.plat, 'alive', lambda pid: board.poll() is None and pid == board.pid))
            eq(new_run().end(), 0, 'a drained stop ends the run')
        stopped = next(i for i, m in enumerate(order) if m.startswith('run stopped'))
        check(order.index('remote') < stopped and order.index('page') < stopped, 'feed, server and page first', order)
        check(board.poll() is not None, 'the board ended before `run stopped`')
        eq(loop.PAGE, [], 'the page is closed and dropped')
    finally:
        board.kill()
        board.wait()
        state_m.C.notes('board.live').unlink(missing_ok=True)
        loop.PAGE.clear()

    print('B144: a start while the old run still holds run.lock and is stopping waits, then takes it')
    held = state_m.plat.lock(state_m.C.notes('run.lock'))
    check(held is not None, 'the old run holds the lock')
    ticks = [0]

    def sleep(_s):  # the old run's process ends on the third look
        ticks[0] += 1
        if ticks[0] == 3:
            held.close()
    with mock.patch.object(teardown, 'stopping', lambda: True), mock.patch.object(teardown.time, 'sleep', sleep):
        got = teardown.wait_last_run(5)
    check(got is not None and ticks[0] == 3, 'it waited for the old run, then took the lock', ticks)
    got.close()
    held = state_m.plat.lock(state_m.C.notes('run.lock'))
    with mock.patch.object(teardown, 'stopping', lambda: False), mock.patch.object(teardown, 'last_event_stopped', lambda: False), \
            mock.patch.object(teardown.time, 'sleep', lambda s: (_ for _ in ()).throw(AssertionError('waited'))):
        try:
            teardown.wait_last_run(5)
            check(False, 'a run that is up and not stopping is refused')
        except SystemExit as e:
            check('another run is going' in str(e), 'refused at once, as before', e)
    held.close()


def test_stall_acted_b907():
    print('B907: a branch head stalled past the limit is ended, logged, and blocked once reaped')
    said: list = []
    run = new_run()
    run.procs[1], run.running[1] = (111, 'sid1', 0), ('B514b', '', set(), set())
    ended: list = []
    clock = [1000.0]
    with ExitStack() as st:
        stubs(st, said, stalled='no transcript activity for 10 min at a prompt', finished_mark=None)
        st.enter_context(mock.patch.object(loop.stall_act.plat, 'terminate', ended.append))
        st.enter_context(mock.patch.object(loop.stall_act.time, 'time', lambda: clock[0]))
        st.enter_context(mock.patch.object(loop.stall_act, 'log', lambda msg, *a, **k: said.append(msg)))
        run.watch_stall(1)
        check(any('looks stalled' in s for s in said), 'stall said once')
        run.watch_stall(1)
        eq(ended, [], 'not acted on before the limit')
        clock[0] += 2 * run.stall
        run.watch_stall(1)
        eq(ended, [111], 'ended at the limit')
        check(any('B514b stalled' in s and 'blocking' in s for s in said), 'the act is logged')
        blocked: list = []
        st.enter_context(mock.patch.object(loop.stall_act, 'block_stalled', lambda tid, b: blocked.append(tid) or True))
        loop.stall_act.block_pending(run)
        eq(blocked, [], 'not blocked while its session is not reaped')
        run.running.pop(1)
        loop.stall_act.block_pending(run)
        eq(blocked, ['B514b'], 'blocked once reaped')
        check(any('B514b blocked' in s for s in said), 'the block is logged')


def test_suspend_retry_b970():
    """A suspend that returns at once without sleeping is logged and retried with backoff; a real sleep is not."""
    said = []
    now = [1000.0]
    with ExitStack() as st:
        st.enter_context(mock.patch.object(loop, 'log', lambda msg, *a, **k: said.append(msg)))
        st.enter_context(mock.patch.object(loop, 'POWER', 'suspend'))
        st.enter_context(mock.patch.object(loop, 'stopping', lambda: False))
        st.enter_context(mock.patch.object(loop.time, 'time', lambda: now[0]))
        st.enter_context(mock.patch.object(loop, 'SLEPT_AT', [-1.0]))
        st.enter_context(mock.patch.object(loop, 'SUSPEND_TRY', [-1.0, 0, 0.0]))
        sus = mock.Mock(return_value=0)
        st.enter_context(mock.patch.object(loop.plat, 'suspend', sus))
        st.enter_context(mock.patch.object(loop.plat, 'sleep_gap', lambda: 0.0))
        slept = mock.Mock(return_value=False)
        st.enter_context(mock.patch.object(loop.plat, 'slept_since', slept))
        idle = 500.0
        loop.shut_down(idle)
        eq(sus.call_count, 1, 'first try')
        check(any('suspend failed' in s for s in said), 'the failure is logged')
        loop.shut_down(idle)
        eq(sus.call_count, 1, 'no retry inside the backoff')
        for _ in range(3):
            now[0] += 1000
            loop.shut_down(idle)
        eq(sus.call_count, 4, 'retried 3 times')
        check(any('gave up' in s for s in said), 'gave up logged')
        now[0] += 5000
        loop.shut_down(idle)
        eq(sus.call_count, 4, 'no more tries in this idle stretch')
        slept.return_value = True
        loop.shut_down(idle + 1)
        eq(sus.call_count, 5, 'a new idle stretch tries again')
        now[0] += 5000
        loop.shut_down(idle + 1)
        eq(sus.call_count, 5, 'a real sleep is not retried')
        check(said[-1].startswith('suspend accepted'), 'the sleep is logged')
    gap = loop.plat.sleep_gap()
    check(not loop.plat.slept_since(gap, wait=0), 'no sleep seen right now')
    with mock.patch.object(loop.plat, 'sleep_gap', lambda: gap + 30):
        check(loop.plat.slept_since(gap, wait=0), 'a 30 s jump of the sleep gap is a sleep')


def test_stuck_merge_restart_t247():
    """T247 (B1266's check): a live Run whose merge thread never ends still restarts onto upgraded code, once the
    due restart has waited twice `[run] restart_wait`; before that the merge holds it."""
    import threading
    import time as time_m
    from agent_runner import merge_run
    said: list = []
    hang = threading.Event()
    t = threading.Thread(target=hang.wait, name='merge:T1', daemon=True)
    t.start()
    restarts: list = []
    with ExitStack() as st:
        stubs(st, said)
        st.enter_context(mock.patch.object(loop_upgrade, 'auto_upgrade', lambda held: None))
        st.enter_context(mock.patch.object(loop_upgrade, 'watch_code', lambda busy: None))
        st.enter_context(mock.patch.object(loop_upgrade, 'restart_if_upgraded', lambda: restarts.append(1)))
        st.enter_context(mock.patch.dict(loop_upgrade.CODE, {'held': True}))
        st.enter_context(mock.patch.object(merge_run, 'stale_repairs', lambda: set()))
        r = new_run()
        r.merging.append(t)
        loop_upgrade.upgrade_tick(r)
        check(r.restart_due and not restarts, 'a fresh due restart waits for the merge under way')
        r.restart_since = time_m.time() - loop_upgrade.restart_wait_s() - 1
        loop_upgrade.upgrade_tick(r)
        check(not restarts, 'past one restart_wait the stuck merge still holds the restart')
        r.restart_since = time_m.time() - 2 * loop_upgrade.restart_wait_s() - 1
        loop_upgrade.upgrade_tick(r)
        eq(restarts, [1], 'past twice restart_wait the run restarts onto the upgrade, the merge still stuck')
        check(t.is_alive() and any('made no end' in m for m in said), 'the restart past the stuck merge is logged')
    hang.set()


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        state_m.init(make(Path(t)))
        return report([test_budget_dir_is_temp_t238, test_state, test_reap, test_answered_ask_and_tell, test_reap_finish_and_ask, test_fill, test_end, test_stop_now_tick, test_stop_ends_own_b144, test_stall_acted_b907, test_suspend_retry_b970, test_stuck_merge_restart_t247])


if __name__ == '__main__':
    sys.exit(main())
