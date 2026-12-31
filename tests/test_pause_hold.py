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
        quiet = mock.patch.multiple(L, stopping=lambda: False, take_keys=lambda: None, forced=lambda: False, write_state=lambda *a: None)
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


def test_stop_while_paused() -> None:
    print('B1290: a stop asked of a paused run ends it now: a paused run never drains, so it said Stopping for ever')
    asked: list = []
    flags = {'force': False}
    stopped: list = []
    run = FakeRun(os.getpid())
    S.PAUSED[0] = True
    try:
        quiet = mock.patch.multiple(
            L, take_keys=lambda: None, write_state=lambda *a: None, log=lambda *a, **k: None,
            stopping=lambda: True, stopped_by=lambda: 'run page',
            forced=lambda: flags['force'],
            ask_stop=lambda how, force=False: (asked.append((how, force)), flags.update(force=force or flags['force'])))
        with quiet, mock.patch.object(pause_hold, 'freeze', lambda *a: []), \
                mock.patch.object(pause_hold, 'thaw', lambda *a: []), \
                mock.patch.object(L.stop_now, 'stop', lambda r: stopped.append(r) or 0):
            L.Run.tick(run)
        eq(asked, [('run page', True)], 'the gentle stop becomes a stop now, by the same asker')
        eq(len(stopped), 1, 'and the run ends this tick, not held by the pause')
    finally:
        S.PAUSED[0] = False
        pause_hold.ended()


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
        quiet = mock.patch.multiple(L, stopping=lambda: False, forced=lambda: False, write_state=lambda *a: None, cli_keys=lambda: [],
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
        quiet = mock.patch.multiple(L, stopping=lambda: False, forced=lambda: False, write_state=lambda *a: None, cli_keys=lambda: [],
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


def test_gate_and_merge_thread() -> None:
    print('B1066: a pause stops the merge gate\'s process group too, and a merge thread starts nothing until Go on')
    if not Path('/proc').exists():
        print('  (no /proc: skipped)')
        return
    import threading
    from agent_runner import freeze, merge
    loop_src = 'import time\nwhile True: time.sleep(0.05)'
    agent = subprocess.Popen([sys.executable, '-c', loop_src], start_new_session=True)
    gate_src = ('import subprocess, sys, time\n'  # the gate (tools/check.sh) and a compiler under it, one group
                f'subprocess.Popen([sys.executable, "-c", {loop_src!r}])\nwhile True: time.sleep(0.05)')
    gate = subprocess.Popen([sys.executable, '-c', gate_src], start_new_session=True)
    tmp = Path(os.environ.get('TMPDIR', '/tmp')) / f'b1066-{os.getpid()}'
    tmp.mkdir(exist_ok=True)
    started = tmp / 'started'
    record = [tmp / 'procs.json']
    t = None
    try:
        kids, end = [], time.monotonic() + 5
        while not kids and time.monotonic() < end:  # the build under the gate is up before the pause
            kids = [int(c) for c in Path(f'/proc/{gate.pid}/task/{gate.pid}/children').read_text().split()]
            time.sleep(0.05)
        run = FakeRun(agent.pid)
        S.PAUSED[0] = True
        quiet = mock.patch.multiple(L, stopping=lambda: False, take_keys=lambda: None, forced=lambda: False, write_state=lambda *a: None,
                                    log=lambda *a, **k: None)
        gates = mock.patch.object(merge, 'gate_runs', lambda: [{'pid': gate.pid, 'rec': 'x'}])
        with quiet, gates:
            L.Run.tick(run)
        eq(wait_state(gate.pid, 'T'), 'T', 'the merge gate is stopped where it is')
        check(kids and wait_state(kids[0], 'T') == 'T', 'and the build under it (same process group)')
        # a merge thread about to start a session (a fix, a release resumed) while paused
        with mock.patch.object(freeze, 'RECORD', record), mock.patch.object(pause_hold, 'forced', lambda: False):
            t = threading.Thread(name='merge:V11', daemon=True, target=lambda: freeze.run(
                [sys.executable, '-c', f'open({str(started)!r}, "w").close()'], timeout=30))
            t.start()
            time.sleep(1.5)
            check(not started.exists(), 'no new process starts while paused')
            S.PAUSED[0] = False
            with quiet, gates:
                L.Run.tick(run)
            check(wait_state(gate.pid, 'S') in ('S', 'R'), 'Go on: the gate carries on where it was (no rerun)')
            t.join(10)
            check(started.exists(), 'Go on: the held start goes ahead')
    finally:
        S.PAUSED[0] = False
        pause_hold.ended()
        for p in (agent, gate):
            try:
                os.killpg(p.pid, 9)
            except OSError:
                pass
            p.wait()
        for f in (started, record[0]):
            f.unlink(missing_ok=True)
        tmp.rmdir()


def test_held_time() -> None:
    print('B1066: the time a pause held a gate does not count toward its time limit')
    pause_hold.ended()
    pause_hold.TOTAL[0] = 0.0
    t0 = pause_hold.held_total(100.0)
    pause_hold.started(100.0)
    eq(pause_hold.held_total(160.0) - t0, 60.0, 'a running pause counts')
    pause_hold.ended(200.0)
    eq(pause_hold.held_total(500.0) - t0, 100.0, 'an ended pause stays counted')
    pause_hold.TOTAL[0] = 0.0


def test_forced_run() -> None:
    print('B1066: a pause typed in one run holds a `run --force` run of the same project too; Go on there as well')
    if not Path('/proc').exists():
        print('  (no /proc: skipped)')
        return
    agent = subprocess.Popen([sys.executable, '-c', 'import time\nwhile True: time.sleep(0.05)'], start_new_session=True)
    f = Path(os.environ.get('TMPDIR', '/tmp')) / f'b1066-pause-{os.getpid()}'
    try:
        quiet = mock.patch.multiple(L, stopping=lambda: False, forced=lambda: False, write_state=lambda *a: None, cli_keys=lambda: [],
                                    P=mock.Mock(take=lambda *a: []), log=lambda *a, **k: None)
        with quiet, mock.patch.object(pause_hold, 'path', lambda: f):
            pause_hold.SEEN[0] = None
            L.KEYS.append('p on')  # typed in the first run
            L.take_keys()
            check(f.exists(), 'the pause is written where every run of the project reads it')
            S.PAUSED[0] = False  # now the forced run, a process of its own that never saw the key
            pause_hold.ended()
            pause_hold.SEEN[0] = False
            run = FakeRun(agent.pid)
            run.a = mock.Mock(force=True)
            L.Run.tick(run)
            eq(S.PAUSED[0], True, 'the --force run is paused too')
            eq(wait_state(agent.pid, 'T'), 'T', 'its session is stopped')
            eq([d for d in run.did if d.startswith('slot') or d == 'after'], [], 'and it starts nothing')
            f.unlink()  # Go on, typed in the first run
            L.Run.tick(run)
            eq(S.PAUSED[0], False, 'Go on reaches it')
            check(wait_state(agent.pid, 'S') in ('S', 'R'), 'its session carries on')
    finally:
        S.PAUSED[0] = False
        pause_hold.ended()
        pause_hold.SEEN[0] = None
        f.unlink(missing_ok=True)
        os.killpg(agent.pid, 9)
        agent.wait()


def test_words() -> None:
    print('B1001: the status words say everything is held')
    for f in ('agent_runner/page/032-status.logic.js', 'agent_runner/page/070-plan.js'):
        text = (ROOT / f).read_text(encoding='utf-8')
        check('no new tasks start' not in text, f'{f}: not the old words')
    check('Paused: everything held' in ''.join(((ROOT / 'agent_runner/page') / f).read_text(encoding='utf-8') for f in ('070-plan.js', '070-plan_need.js', '070-plan_task.js')), 'the new words')


def test_setsid_child() -> None:
    print('B1248b: a setsid child in a slot scope stops on pause and goes on after')
    import shutil
    import tempfile
    if not sys.platform.startswith('linux') or not shutil.which('systemd-run'):
        print('  skipped: no systemd-run here')
        return
    unit = f'agent-runner-test-b1248b-{os.getpid()}'
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'ticks'
        loop = f'while :; do echo x >> {f}; sleep 0.05; done'
        p = subprocess.Popen(['systemd-run', '--user', '--scope', '--quiet', f'--unit={unit}', '--', 'sh', '-c',
                              f"setsid sh -c '{loop}' & sleep 60"], start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            end = time.monotonic() + 5
            while (not f.exists() or f.stat().st_size < 4) and time.monotonic() < end:
                time.sleep(0.05)
            if not f.exists():
                print('  skipped: no user systemd scope here')
                return
            pause_hold.FROZEN.clear()
            pause_hold.freeze({'B1': (p.pid, None)}, extra=[])
            time.sleep(0.3)
            n = f.stat().st_size
            time.sleep(0.5)
            eq(f.stat().st_size, n, 'the setsid child is held while paused')
            pause_hold.thaw({})
            time.sleep(0.5)
            check(f.stat().st_size > n, 'the setsid child goes on after')
        finally:
            pause_hold.thaw({})
            subprocess.run(['systemctl', '--user', 'kill', '-s', 'KILL', f'{unit}.scope'], capture_output=True)
            p.wait(timeout=10)


if __name__ == '__main__':
    raise SystemExit(report([test_setsid_child, test_tick, test_stop_while_paused, test_keeper, test_alone, test_gate_and_merge_thread, test_held_time, test_forced_run, test_words]))
