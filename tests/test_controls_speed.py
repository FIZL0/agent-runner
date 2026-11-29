"""F558: a run control from the run page reaches the run in under a second, and a slow one is logged."""
from __future__ import annotations
import time
from pathlib import Path
from unittest import mock
from _check import check, eq, report
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import stop_now, control_speed  # noqa: E402
from agent_runner import state as S  # noqa: E402
from _ui_model import in_tmp, fake_run  # noqa: E402

KEYS = {'start': [], 'pause': ['pause'], 'go_on': ['pause', '--off'], 'slot_add': ['slots', '+1'],
        'slot_remove': ['slots', '-1'], 'force': ['force'], 'caps_on': ['force', '--off'], 'stop': ['stop'],
        'stop_undo': ['stop', '--undo']}


@in_tmp
def test_each_control_acts_under_a_second(tmp: Path) -> None:
    fake_run(tmp)
    took = {}
    tapped = [0.0]

    def fake_loop():  # the run's take-keys: what the run does with a key it finds
        took[cur[0]] = time.monotonic() - tapped[0]
    cur = ['']
    with mock.patch.object(U, 'RUN', [lambda argv: (0, 'ok')]), mock.patch.object(stop_now, 'ON_KEYS', [fake_loop]):
        for key in KEYS:
            cur[0] = key
            tapped[0] = time.monotonic()
            r = U.run_control(key, confirm=True)
            eq(r['ok'], True, f'{key} runs')
            check(key in took and took[key] < 1.0, f'{key}: the run acts in under 1 s ({took.get(key)})')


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
    with mock.patch.object(U, 'RUN', [lambda argv: (0, 'ok')]), mock.patch.object(stop_now, 'ON_KEYS', []), \
            mock.patch.object(S, 'log', lambda m, *a, **k: said.append(m)), \
            mock.patch.object(U.time, 'monotonic', lambda: next(clock, 2.5)):
        U.run_control('pause')
    check(any(m.startswith('slow run page control: pause') for m in said), f'a control over 1 s is logged: {said}')


if __name__ == '__main__':
    raise SystemExit(report([test_each_control_acts_under_a_second, test_no_run_here_wakes_nothing,
                             test_slow_control_is_logged]))
