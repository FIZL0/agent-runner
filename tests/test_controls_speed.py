"""F558: a run control from the run page reaches the run in under a second, and a slow one is logged."""
from __future__ import annotations
import threading
import time
from pathlib import Path
from unittest import mock
from _check import check, eq, report
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import ui_model_actions as UA  # noqa: E402
from agent_runner import stop_now, control_speed  # noqa: E402
from agent_runner import state as S  # noqa: E402
from _ui_model import in_tmp, fake_run  # noqa: E402

KEYS = {'start': [], 'pause': ['pause'], 'go_on': ['pause', '--off'], 'slot_add': ['slots', '+1'],
        'slot_remove': ['slots', '-1'], 'slots_set': ['slots', '3'], 'force': ['force'], 'caps_on': ['force', '--off'],
        'stop': ['stop'], 'stop_undo': ['stop', '--undo'], 'stop_now': ['stop', '--force']}


@in_tmp
def test_each_control_acts_under_a_second(tmp: Path) -> None:
    """A fake run loop naps 10 s between ticks, as Run.go does; the control must wake it and be acted on in < 1 s."""
    fake_run(tmp)
    took = {}
    tapped = [0.0]
    cur = ['']
    over = threading.Event()

    def fake_loop():
        while not over.is_set():
            S.WAKE.wait(10)  # loop.nap
            S.WAKE.clear()
            if cur[0] and cur[0] not in took:
                took[cur[0]] = time.monotonic() - tapped[0]
    S.WAKE.clear()
    t = threading.Thread(target=fake_loop, daemon=True)
    t.start()
    with mock.patch.object(UA, 'RUN', [lambda argv: (0, 'ok')]), \
            mock.patch.object(stop_now, 'ON_KEYS', [S.WAKE.set]):  # the run's take-keys, which ends by waking the loop
        for key in KEYS:
            tapped[0] = time.monotonic()
            cur[0] = key
            r = U.run_control(key, n='3', confirm=True)
            eq(r['ok'], True, f'{key} runs')
            end = time.monotonic() + 2
            while key not in took and time.monotonic() < end:
                time.sleep(0.01)
            check(key in took and took[key] < 1.0, f'{key}: the run acts in under 1 s ({took.get(key)})')
    over.set()
    S.WAKE.set()
    t.join(2)
    S.WAKE.clear()


@in_tmp
def test_no_run_here_wakes_nothing(tmp: Path) -> None:
    fake_run(tmp)
    with mock.patch.object(stop_now, 'ON_KEYS', []):
        eq(control_speed.nudge('pause'), False, 'no run in this process: the watcher takes the key')
    hit = []
    with mock.patch.object(stop_now, 'ON_KEYS', [lambda: hit.append(1)]):
        eq(control_speed.nudge('task_drop'), False, 'not a run control: nothing nudged')
        eq(hit, [], 'and the run is not called')

    def boom():
        raise OSError('busy')
    S.WAKE.clear()
    with mock.patch.object(stop_now, 'ON_KEYS', [boom]):
        eq(control_speed.nudge('stop'), True, 'a failing take still counts')
        check(S.WAKE.is_set(), 'and wakes the loop instead')
    S.WAKE.clear()


@in_tmp
def test_slow_control_is_logged(tmp: Path) -> None:
    fake_run(tmp)
    said = []
    clock = iter([0.0, 2.5])
    with mock.patch.object(UA, 'RUN', [lambda argv: (0, 'ok')]), mock.patch.object(stop_now, 'ON_KEYS', []), \
            mock.patch.object(S, 'log', lambda m, *a, **k: said.append(m)), \
            mock.patch.object(U.time, 'monotonic', lambda: next(clock, 2.5)):
        U.run_control('pause')
    check(any(m.startswith('slow run page control: pause') for m in said), f'a control over 1 s is logged: {said}')


def _slow_run(calls: list, secs: float = 5.0):
    """B1300: a subprocess runner as slow as a loaded machine's: every call takes `secs`."""
    def run(argv):
        calls.append(list(argv))
        time.sleep(secs)
        return 0, 'ok'
    return mock.patch.object(UA, 'RUN', [run])


@in_tmp
def test_fast_controls_answer_at_once_in_the_runs_process(tmp: Path) -> None:
    """B1300: the page served by the run's own process does a FAST control in this process, not by a new one."""
    fake_run(tmp)
    calls = []
    with _slow_run(calls), mock.patch.object(stop_now, 'ON_KEYS', [S.WAKE.set]):
        for key in [k for k in KEYS if k not in ('start', 'stop_now')]:
            t0 = time.monotonic()
            r = U.run_control(key, n='3', confirm=True)
            took = time.monotonic() - t0
            eq(r['ok'], True, f'{key} runs ({r.get("out")})')
            check(took < 0.3, f'{key} answers in under 0.3 s ({took:.2f} s)')
        S.C.notes('STOP').unlink(missing_ok=True)
    eq(calls, [], 'no new process was started')
    S.WAKE.clear()


@in_tmp
def test_quick_slot_presses_go_as_one(tmp: Path) -> None:
    """B1300: page-only, three quick Slot -1 presses from 5 give 2 slots, in at most two commands."""
    fake_run(tmp)
    calls, rs = [], []
    with _slow_run(calls, 2.0), mock.patch.object(stop_now, 'ON_KEYS', []):
        ts = []
        for _ in range(3):
            ts.append(threading.Thread(target=lambda: rs.append(U.run_control('slot_remove'))))
            ts[-1].start()
            time.sleep(0.05)
        for t in ts:
            t.join(10)
    check(len(calls) <= 2, f'at most two commands: {calls}')
    eq(5 + sum(int(c[1]) for c in calls), 2, f'the final count is 2: {calls}')
    check(all(r['ok'] for r in rs), f'every press is ok: {rs}')


if __name__ == '__main__':
    raise SystemExit(report([test_each_control_acts_under_a_second, test_no_run_here_wakes_nothing,
                             test_slow_control_is_logged, test_fast_controls_answer_at_once_in_the_runs_process,
                             test_quick_slot_presses_go_as_one]))
