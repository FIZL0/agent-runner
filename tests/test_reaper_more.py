"""B1368: the other places that start an agent or a project command end what it leaves running (after B1351):
done's gate, state.hook (before_start, join, retest, slot_clean), on_exit, until checks, tool checks, the review
one-shot; each on a normal end and on a time-out or stop."""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

from _check import FAILED, ROOT, check

from agent_runner import config, exit_hook, gitops, plat, review, sched, shared_tools, state, until

tmp = Path(tempfile.mkdtemp(prefix='ar-reaper-more-'))
LINUX = sys.platform.startswith('linux')


def detach(name: str) -> str:
    """A shell command that leaves a setsid-detached sleep, its pid in tmp/<name>."""
    return f'setsid sleep 300 </dev/null >/dev/null 2>&1 & echo $! > {tmp / name}'


def pid_of(name: str) -> int:
    end = time.monotonic() + 30
    while time.monotonic() < end:
        f = tmp / name
        if f.exists() and f.read_text().strip():
            return int(f.read_text())
        time.sleep(0.05)
    return 0


def gone(pid: int, s: float = 20) -> bool:
    end = time.monotonic() + s
    while time.monotonic() < end:
        if not plat.alive(pid):
            return True
        time.sleep(0.05)
    return False


def ends(name: str, what: str) -> None:
    pid = pid_of(name)
    check(pid and gone(pid), f'{what}: the detached process it left is gone after', f'pid {pid}')
    if pid and plat.alive(pid):
        os.kill(pid, 9)


def main() -> None:
    if not LINUX:
        print('skipped: the reaper is Linux only')
        return
    state.share(C=config.cfg(ROOT), SLOTS_DIR=tmp / 'slots')
    state.C, state.SLOTS_DIR = state.C or config.cfg(ROOT), tmp / 'slots'
    import agent_runner.slots as slots
    slots.C = state.C
    state.C.run['command_timeout'] = 30
    rc, _ = gitops.shell(detach('shell') + '; echo hi', tmp, None, 30)
    check(rc == 0, 'gitops.shell ran the command')
    ends('shell', "done's gate and state.hook (gitops.shell)")
    rc, _ = gitops.shell(detach('shell2') + '; sleep 100', tmp, None, 2)
    check(rc is None, 'gitops.shell stops a command past its time')
    ends('shell2', 'gitops.shell past its time')
    from agent_runner import done
    rc, _ = done.gate(ROOT, cmd=detach('gate'))
    ends('gate', "done's gate")
    state.hook('before_start', detach('hook'), tmp)
    ends('hook', 'state.hook (before_start)')

    # on_exit: a slot's worktree, ended by itself, and stopped past its time
    d = state.SLOTS_DIR / 's97'
    made = not d.exists()
    d.mkdir(parents=True, exist_ok=True)
    try:
        state.C.run['on_exit'] = detach('exit1')
        exit_hook.start(97)
        ends('exit1', 'on_exit')
        end = time.monotonic() + 20
        while 97 in exit_hook.busy() and time.monotonic() < end:
            time.sleep(0.1)
        state.C.run['on_exit'] = detach('exit2') + '; sleep 100'
        exit_hook.start(97)
        pid_of('exit2')
        n, p, _, cmd, why = exit_hook.GOING[-1]
        exit_hook.GOING[-1] = (n, p, time.monotonic() - 1, cmd, why)
        exit_hook.busy()
        ends('exit2', 'on_exit stopped past its time')
    finally:
        if made:
            d.rmdir()

    # until check:NAME and a tool's check, normal and past their time
    state.C.run['checks'] = {'x': {'cmd': detach('until1')}}
    until._named('x', state.C)
    ends('until1', 'an until check')
    state.C.run['checks'] = {'x': {'cmd': detach('until2') + '; sleep 100'}}
    old = until.CHECK_TIMEOUT
    until.CHECK_TIMEOUT = 2
    until._named('x', state.C)
    until.CHECK_TIMEOUT = old
    ends('until2', 'an until check past its time')
    shared_tools.run_check(detach('tool1'), state.C)
    ends('tool1', "a tool's check")
    old = shared_tools.CHECK_TIMEOUT
    shared_tools.CHECK_TIMEOUT = 2
    shared_tools.run_check(detach('tool2') + '; sleep 100', state.C)
    shared_tools.CHECK_TIMEOUT = old
    ends('tool2', "a tool's check past its time")

    # the review one-shot: an agent that leaves a detached process, and one past its time
    agent = tmp / 'agent'
    agent.write_text(f'#!/bin/sh\ncat >/dev/null\n{detach("review1")}\necho findings\n')
    agent.chmod(0o755)
    state.C.run['agent'] = str(agent)
    held, sched.agent_held = sched.agent_held, lambda: ''
    try:
        said, why = review.claude_once('m', 'text', tmp)
        check(said == 'findings', 'the review one-shot answered', why)
        ends('review1', 'the review one-shot')
        agent.write_text(f'#!/bin/sh\ncat >/dev/null\n{detach("review2")}\nsleep 100\n')
        old, review.TIMEOUT = review.TIMEOUT, 2
        said, why = review.claude_once('m', 'text', tmp)
        review.TIMEOUT = old
        check(not said, 'the review one-shot past its time gives no answer', why)
        ends('review2', 'the review one-shot past its time')
    finally:
        sched.agent_held = held
    fix_stopped()


def fix_stopped() -> None:
    """T338 (B1351's skipped check): a stop now of a fix session on a live run ends what it left detached."""
    import threading
    from agent_runner import freeze, merge, stop_now
    rec = tmp / 'merge.procs'
    freeze.RECORD[:] = [rec]  # a live run lists what `freeze.run` starts here
    old_cmd, old_c, old_gates = merge.fix_cmd, merge.C, merge.gate_runs
    merge.fix_cmd = lambda _p: ['sh', '-c', detach('fix1') + '; sleep 100']
    merge.C = state.C
    merge.gate_runs = lambda: []
    got: list = []

    def go() -> None:
        try:
            got.append(merge.fix_session('p', tmp, open(tmp / 'fix.log', 'w')))
        except BaseException as e:  # noqa: BLE001 - the stop's end, whatever it raises
            got.append(e)
    t = threading.Thread(target=go, daemon=True)
    try:
        t.start()
        pid_of('fix1')
        end = time.monotonic() + 20
        while not (rec.exists() and rec.read_text().strip() not in ('', '[]')) and time.monotonic() < end:
            time.sleep(0.05)
        check(rec.exists(), 'the live run listed the fix session')

        class Notes:
            def notes(self, _name):
                return rec
        c, state.C = state.C, Notes()
        try:
            stop_now.end_merges()
        finally:
            state.C = c
        t.join(30)
        check(not t.is_alive() and got and got[0] != 0, 'the stop now ended the fix session', repr(got))
        ends('fix1', 'a stop now of a fix session')
    finally:
        merge.fix_cmd, merge.C, merge.gate_runs = old_cmd, old_c, old_gates
        freeze.RECORD[:] = []


if __name__ == '__main__':
    main()
    print('FAILED' if FAILED else 'ok')
    sys.exit(1 if FAILED else 0)
