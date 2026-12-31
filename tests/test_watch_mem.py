#!/usr/bin/env python3
"""B1304a: the memory guard (split from test_watch.py, C119).

    python3 tests/test_watch_mem.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from _check import check, eq, report


def test_memory_guard_gate_and_two_runs():
    """B1304a: a merge gate's process is never the one ended for low memory, another project's AGENT_RUNNER=1
    process is not this run's, and one guard per machine acts on a shortage."""
    import subprocess
    import time as _t
    import types
    from agent_runner import state, watch_mem as WM
    G = WM.GB
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        home, root, other = t / 'runs' / 'p', t / 'p', t / 'q'
        for d in (home / 'merge', home / 's1', root, other):
            d.mkdir(parents=True)
        cfg = types.SimpleNamespace(run={'proc_max_gb': 'auto', 'min_free_mem_gb': 4}, root=root)
        with mock.patch.object(state, 'SLOTS_DIR', home), mock.patch.object(state, 'C', cfg):
            base = {k: v for k, v in os.environ.items() if not k.startswith('AGENT_RUNNER')}
            sleep = lambda env, cwd: subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'],
                                                      env={**base, **env}, cwd=str(cwd))
            gate, slot, theirs = sleep({}, home / 'merge'), sleep({}, home / 's1'), sleep({'AGENT_RUNNER': '1'}, other)
            try:
                _t.sleep(0.5)
                procs = WM.runner_procs()
                found = {p for p, _, _ in procs}
                check({gate.pid, slot.pid} <= found, "the run's gate and slot processes are its own")
                check(theirs.pid not in found, "another project's AGENT_RUNNER=1 process is not this run's")
                eq(WM.gate_pids(procs) & {gate.pid, slot.pid}, {gate.pid}, "the merge worktree's process is a gate's")
                fake = [(gate.pid, 20 * G, 'ld'), (slot.pid, 6 * G, 'cargo')]
                eq([p for p, _ in WM.mem_hogs(fake, 2 * G, 128 * G, WM.gate_pids(procs))], [slot.pid],
                   "low memory: the biggest non-gate process, never the gate's linker")
                eq(WM.mem_hogs(fake[:1], 2 * G, 128 * G, {gate.pid}), [], 'only a gate: nothing ended for low memory')
                eq([p for p, _ in WM.mem_hogs([(gate.pid, 40 * G, 'ld')], 60 * G, 128 * G, {gate.pid})], [gate.pid],
                   'a gate past proc_max_gb is still ended')
            finally:
                for p in (gate, slot, theirs):
                    p.kill()
                    p.wait()
        b = t / 'budget'
        eq(WM.shortage_turn(b, 1000.0), True, 'the first run to see a shortage acts')
        eq(WM.shortage_turn(b, 1005.0), False, 'a second run seeing the same shortage does not')
        eq(WM.shortage_turn(b, 1000.0 + WM.SHORTAGE_GAP + 1), True, 'once the gap is past, a guard acts again')


if __name__ == '__main__':
    sys.exit(report([test_memory_guard_gate_and_two_runs]))
