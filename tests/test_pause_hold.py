"""B1001: Pause holds everything in place: the running agents are stopped (state T), no slot, merge or after step
runs while paused, and Go on lets each one carry on where it was.

    python3 tests/test_pause_hold.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

from _check import check, eq, report

from agent_runner import loop as L  # noqa: E402
from agent_runner import pause_hold  # noqa: E402
from agent_runner import state as S  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def proc_state(pid: int) -> str:
    try:
        return Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[0]
    except OSError:
        return '?'


def wait_state(pid: int, want: str) -> str:
    end = time.monotonic() + 5
    while (got := proc_state(pid)) != want and time.monotonic() < end:
        time.sleep(0.05)
    return got


class FakeRun:
    """Just what Run.tick touches, each step noted."""
    def __init__(self, pid: int) -> None:
        self.procs, self.running, self.held_merges, self.free_at = {1: (pid, 'sid', 0.0)}, {1: ('F1',)}, [], {1: 0}
        self.did: list[str] = []
        self.tagged = None

    def top(self): self.did.append('top')
    def follow_renames(self): self.did.append('renames')
    def slot(self, n): self.did.append(f'slot{n}')
    def after(self): self.did.append('after')
    def end(self): self.did.append('end')


def test_tick() -> None:
    print('B1001: a paused tick freezes the agents and runs no slot, merge or after step; Go on resumes them')
    if not Path('/proc').exists():
        print('  (no /proc: skipped)')
        return
    p = subprocess.Popen([sys.executable, '-c', 'import time\nwhile True: time.sleep(0.05)'], start_new_session=True)
    try:
        run = FakeRun(p.pid)
        S.PAUSED[0] = True
        quiet = mock.patch.multiple(L, take_keys=lambda: None, forced=lambda: False, write_state=lambda *a: None)
        with quiet:
            L.Run.tick(run)
        eq(wait_state(p.pid, 'T'), 'T', 'the agent is stopped where it is')
        eq([d for d in run.did if d.startswith('slot') or d == 'after'], [], 'no slot reaped or filled, no merge or after step')
        S.PAUSED[0] = False
        run.did.clear()
        with quiet:
            L.Run.tick(run)
        check(wait_state(p.pid, 'S') in ('S', 'R'), 'Go on: the agent carries on')
        check('slot1' in run.did and 'after' in run.did, 'Go on: the tick runs its steps again')
    finally:
        S.PAUSED[0] = False
        os.killpg(p.pid, 9)
        p.wait()


def test_keeper() -> None:
    print('B1054: the session that runs pause keeps going while the others stop; Go on resumes the rest')
    if not Path('/proc').exists():
        print('  (no /proc: skipped)')
        return
    agent = ('import subprocess, sys, time\n'  # slot 2's agent runs `pause` as a command in a session of its own
             'r = subprocess.run([sys.executable, "-c", "from agent_runner import pause_hold; print(pause_hold.caller())"],'
             ' start_new_session=True, capture_output=True, text=True)\n'
             'print(r.stdout.strip(), flush=True)\nwhile True: time.sleep(0.05)')
    env = {**os.environ, 'PYTHONPATH': str(ROOT)}
    ps = [subprocess.Popen([sys.executable, '-c', 'import time\nwhile True: time.sleep(0.05)'], start_new_session=True),
          subprocess.Popen([sys.executable, '-c', agent], start_new_session=True, stdout=subprocess.PIPE, text=True,
                           cwd=ROOT, env=env)]
    try:
        run = FakeRun(ps[0].pid)
        run.procs[2] = (ps[1].pid, 'sid2', 0.0)
        quiet = mock.patch.multiple(L, forced=lambda: False, write_state=lambda *a: None, cli_keys=lambda: [],
                                    P=mock.Mock(take=lambda *a: []), log=lambda *a, **k: None)
        with quiet:
            pids = ps[1].stdout.readline().strip()
            check(str(ps[1].pid) in pids.split(','), f'caller names slot 2\'s agent above it: {pids}')
            L.KEYS.append(f'p on {pids}')  # what `pause` sends
            L.Run.tick(run)
        eq(S.PAUSED[0], True, 'the run is paused')
        eq(wait_state(ps[0].pid, 'T'), 'T', 'slot 1 is stopped')
        time.sleep(0.2)
        check(proc_state(ps[1].pid) in ('S', 'R'), 'slot 2, which paused, keeps running')
        with quiet:
            L.KEYS.append('p off')
            L.Run.tick(run)
        check(wait_state(ps[0].pid, 'S') in ('S', 'R'), 'Go on: slot 1 carries on')
        eq(pause_hold.KEEP, set(), 'Go on forgets who paused')
    finally:
        S.PAUSED[0] = False
        for p in ps:
            os.killpg(p.pid, 9)
            p.wait()


def test_alone() -> None:
    print('F715: a task that runs alone holds the others, keeps going, and the hold ends when it ends')
    if not Path('/proc').exists():
        print('  (no /proc: skipped)')
        return
    loop_src = 'import time\nwhile True: time.sleep(0.05)'
    ps = [subprocess.Popen([sys.executable, '-c', loop_src], start_new_session=True) for _ in range(2)]
    logs: list[str] = []
    try:
        run = FakeRun(ps[0].pid)
        run.procs[2] = (ps[1].pid, 'sid2', 0.0)
        quiet = mock.patch.multiple(L, forced=lambda: False, write_state=lambda *a: None, cli_keys=lambda: [],
                                    P=mock.Mock(take=lambda *a: []), log=lambda m, *a, **k: logs.append(m))
        eq(pause_hold.own_key(['p alone'])[0].startswith('p alone '), True, '`p alone` carries the pids above it')
        with quiet:
            L.KEYS.append('p alone')
            L.Run.tick(run)
        eq(S.PAUSED[0], False, '`p alone` from no session is ignored')
        with quiet:
            L.KEYS.append('p on')  # held already, by the person: both stop
            L.Run.tick(run)
        eq(wait_state(ps[1].pid, 'T'), 'T', 'slot 2 is stopped by the pause')
        with quiet:
            L.KEYS.append(f'p alone {ps[1].pid}')
            L.Run.tick(run)
        eq(S.PAUSED[0], True, 'the run is held')
        eq(pause_hold.ALONE[0], True, 'held for one task alone')
        eq(wait_state(ps[0].pid, 'T'), 'T', 'slot 1 is stopped')
        check(proc_state(ps[1].pid) in ('S', 'R'), 'slot 2, running alone, keeps going')
        pause_hold.SINCE[0] = time.time() - 31 * 60
        with quiet:
            L.Run.tick(run)
        check(any('paused for 31 min' in m for m in logs), f'a pause over 30 min is flagged: {logs}')
        n = len(logs)
        with quiet:
            L.Run.tick(run)
        check(not any('paused for' in m for m in logs[n:]), 'flagged once')
        os.killpg(ps[1].pid, 9)
        ps[1].wait()
        with quiet:
            L.Run.tick(run)
        eq(S.PAUSED[0], False, 'its session ended: the hold ends')
        eq(pause_hold.paused_since(), None, 'no pause time left')
        with quiet:
            L.Run.tick(run)
        check(wait_state(ps[0].pid, 'S') in ('S', 'R'), 'slot 1 carries on')
    finally:
        S.PAUSED[0] = False
        pause_hold.ended()
        for p in ps:
            try:
                os.killpg(p.pid, 9)
            except OSError:
                pass
            p.wait()


def test_words() -> None:
    print('B1001: the status words say everything is held')
    for f in ('agent_runner/page/032-status.logic.js', 'agent_runner/page/070-plan.js'):
        text = (ROOT / f).read_text(encoding='utf-8')
        check('no new tasks start' not in text, f'{f}: not the old words')
    check('Paused: everything held' in (ROOT / 'agent_runner/page/070-plan.js').read_text(encoding='utf-8'), 'the new words')


if __name__ == '__main__':
    raise SystemExit(report([test_tick, test_keeper, test_alone, test_words]))
