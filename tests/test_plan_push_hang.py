#!/usr/bin/env python3
"""B1235: a hung remote never holds the plan lock, and a held plan lock never ends a run.

    python3 tests/test_plan_push_hang.py        (temp repos with a local remote, about 20 s; POSIX)
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from _check import RUN, check, eq, git, report

from agent_runner import plat  # noqa: E402


def _kill_group(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGKILL)
    except (OSError, AttributeError):
        pass


def test_hung_push_frees_the_lock() -> None:
    print('plan add: a push that never answers leaves the lock free, and add returns (B1235)')
    if os.name == 'nt':
        print('  skipped on Windows: the hook below is a shell script')
        return
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        git(tmp, 'init', '-q', '--bare', '-b', 'main', 'origin.git')
        root = tmp / 'main'
        git(tmp, 'init', '-q', '-b', 'main', 'main')
        git(root, 'commit', '-q', '--allow-empty', '-m', 'start')
        git(root, 'remote', 'add', 'origin', str(tmp / 'origin.git'))
        git(root, 'push', '-q', '-u', 'origin', 'main')
        (root / 'runner.toml').write_text('[run]\ntest = "true"\n', encoding='utf-8')
        # a credential helper that hangs (gh auth status) stands here as a pre-push hook that hangs: both are a
        # child of git's that keeps its output open after git itself is killed
        hook = root / '.git/hooks/pre-push'
        hook.write_text('#!/bin/sh\nsleep 90\n', encoding='utf-8')
        hook.chmod(0o755)
        env = {**os.environ, 'AGENT_RUNNER_PUSH_WAIT': '2'}
        p = subprocess.Popen([sys.executable, str(RUN), 'plan', 'add', 'R', 'the parser', '--files', 'x.py'],
                             cwd=str(root), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
                             start_new_session=True)
        t0 = time.time()
        try:
            out, err = p.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            _kill_group(p.pid)
            out, err = p.communicate()
        took = time.time() - t0
        check(took < 20, 'plan add returns within seconds', f'{took:.0f}s')
        eq(p.returncode, 0, 'and succeeds')
        has_commit = 'plan: add R the parser' in git(root, 'log', '-1', '--format=%s')
        check(has_commit, 'the edit is committed here')
        f = plat.lock(root / '.runner/plan.lock')
        check(f is not None, 'the plan lock is free while the push hangs')
        if f:
            f.close()
        check('background' in err, 'it says the push goes on in the background', err)
        pid = root / '.runner/plan-push.pid'
        if pid.exists():
            for ln in pid.read_text().split():
                _kill_group(int(ln))


def test_held_lock_keeps_the_run() -> None:
    print('the run: a plan lock held past the wait skips the tick, names the holder, notifies once (B1235)')
    from agent_runner import plan_lock_wait as W, plansync
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        lock = tmp / 'plan.lock'

        class C:
            plan_repo = ''
            plan_dir = tmp
            notes = staticmethod(lambda *a: tmp / a[0])
        holder = subprocess.Popen([sys.executable, '-c', (
            'import fcntl,sys,time,os\nf=open(sys.argv[1],"a+")\nfcntl.flock(f,fcntl.LOCK_EX)\n'
            'f.seek(0);f.truncate();f.write(f"{os.getpid()} git push -q origin main\\n");f.flush()\n'
            'print("ok",flush=True)\ntime.sleep(60)'), str(lock)], stdout=subprocess.PIPE, text=True)
        try:
            holder.stdout.readline()
            was = plansync.LOCK_WAIT
            plansync.LOCK_WAIT = 0.5
            logs, alarms, ticks = [], [], []
            clock = [1000.0]

            def tick():
                ticks.append(1)
                with plansync.locked(C):
                    return 0
            guard = W.Guard(logs.append, lambda t, b: alarms.append((t, b)), now=lambda: clock[0])
            got = guard.tick(tick)
            eq(got, None, 'a held lock skips the tick: the run goes on')
            check(any(str(holder.pid) in ln and 'git push' in ln for ln in logs), 'the log names the holder', logs)
            eq(alarms, [], 'no notify yet')
            clock[0] += 400
            eq(guard.tick(tick), None, 'still held after 400 s: the run still goes on')
            eq(alarms, [], 'no notify before 10 minutes')
            clock[0] += 300
            guard.tick(tick)
            eq(len(alarms), 1, 'past 10 minutes: one notify')
            guard.tick(tick)
            eq(len(alarms), 1, 'and only one')
        finally:
            plansync.LOCK_WAIT = was
            holder.kill()
            holder.wait()
        eq(guard.tick(tick), 0, 'once free, ticks run again')
        check(any('free again' in ln for ln in logs), 'and the log says so', logs)


def test_group_killed() -> None:
    print('a network git step that times out ends with its whole process group (B1235)')
    if os.name == 'nt':
        return
    from agent_runner.gitops import run_group
    t0 = time.time()
    r = run_group(['sh', '-c', 'sleep 30 & sleep 30'], Path('.'), dict(os.environ), 1)
    check(time.time() - t0 < 10, 'it returns soon after the timeout, a child holding its output or not')
    eq(r.returncode, 124, 'as a timeout')


if __name__ == '__main__':
    sys.exit(report([test_group_killed, test_hung_push_frees_the_lock, test_held_lock_keeps_the_run]))
