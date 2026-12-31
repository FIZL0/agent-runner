#!/usr/bin/env python3
"""B1355: an idle run does not scan all of /proc on every tick, nor read every process's environment on every
memory look.

    python3 tests/test_idle_scan.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path
from unittest import mock

from _check import check, report


def test_low_priority_needs_no_proc_scan():
    """The run's cgroup holding only its own tree: switching priority reads its parents, not every process."""
    from agent_runner import plat
    with tempfile.TemporaryDirectory() as t:
        cg = Path(t)
        (cg / 'cgroup.procs').write_text(f'{os.getpid()}\n')
        scans = []
        with mock.patch.object(plat, 'CGROUP', cg), mock.patch.object(plat, '_cgroup_of', lambda pid: cg), \
                mock.patch.object(plat, '_tree_pids', lambda root: scans.append(root) or [root]):
            (cg / 'cgroup.controllers').write_text('cpu\n')
            plat._cgroup_idle(os.getpid(), True)
        check(scans == [], 'no whole-/proc scan when the cgroup is already the run\'s own')
        (cg / 'cgroup.procs').write_text(f'{os.getpid()}\n1\n')
        with mock.patch.object(plat, 'CGROUP', cg), mock.patch.object(plat, '_cgroup_of', lambda pid: cg), \
                mock.patch.object(plat, '_tree_pids', lambda root: scans.append(root) or [root]), \
                mock.patch.object(plat.sp, 'run', lambda *a, **k: types.SimpleNamespace(returncode=1)):
            plat._cgroup_idle(os.getpid(), True)
        check(scans == [os.getpid()], 'a shared cgroup (another process in it): the tree is scanned to move it')
    check(plat._below(os.getpid(), os.getppid()), 'a child is below its parent')
    check(not plat._below(os.getppid(), os.getpid()), 'a parent is not below its child')


def test_runner_procs_reads_environ_once():
    """A process outside the run's folders has its environment read on the first look only; it is still found
    when its environment makes it ours."""
    from agent_runner import state, watch_mem as WM
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        home, root = t / 'runs' / 'p', t / 'p'
        for d in (home / 's1', root):
            d.mkdir(parents=True)
        cfg = types.SimpleNamespace(run={}, root=root)
        base = {k: v for k, v in os.environ.items() if not k.startswith('AGENT_RUNNER')}
        p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'],
                             env={**base, 'AGENT_RUNNER_WORKTREE': str(home / 's1')}, cwd=str(t))
        try:
            time.sleep(0.5)
            reads = []
            real = Path.read_bytes
            def counted(self):
                if self.name == 'environ':
                    reads.append(self)
                return real(self)
            with mock.patch.object(state, 'SLOTS_DIR', home), mock.patch.object(state, 'C', cfg), \
                    mock.patch.object(Path, 'read_bytes', counted):
                first = {q for q, _, _ in WM.runner_procs()}
                n = len(reads)
                second = {q for q, _, _ in WM.runner_procs()}
            check(p.pid in first and p.pid in second, 'a process whose worktree is ours is found on both looks')
            again = set(reads[n:]) & set(reads[:n])  # a process started between the looks is read once, rightly
            check(n > 0 and not again, f'the second look read no environment again ({n} then {len(again)})')
        finally:
            p.kill()
            p.wait()


if __name__ == '__main__':
    sys.exit(report([test_low_priority_needs_no_proc_scan, test_runner_procs_reads_environ_once]))
