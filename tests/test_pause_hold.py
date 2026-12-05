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


def test_words() -> None:
    print('B1001: the status words say everything is held')
    for f in ('agent_runner/page/032-status.logic.js', 'agent_runner/page/070-plan.js'):
        text = (ROOT / f).read_text(encoding='utf-8')
        check('no new tasks start' not in text, f'{f}: not the old words')
    check('Paused: everything held' in (ROOT / 'agent_runner/page/070-plan.js').read_text(encoding='utf-8'), 'the new words')


if __name__ == '__main__':
    raise SystemExit(report([test_tick, test_words]))
