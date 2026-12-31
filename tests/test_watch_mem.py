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


def test_low_memory_spell_two_runs_live():
    """T280: B1304a's skipped check, as close as is safe: two runs' real memory_watch loops, each with a live
    gate and slot process, through one low-memory spell (only /proc/meminfo is faked: a real spell would end
    other sessions' work on this machine). The gate is never ended, and only one run's guard ends anything."""
    import subprocess
    import time as _t
    import types
    from agent_runner import state, watch_guard as WG, machine_budget as MB, shared_tools
    G = WG.GB
    real_path = WG.Path
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        meminfo = t / 'meminfo'
        meminfo.write_text(f'MemTotal: {128 * G // 1024} kB\nMemAvailable: {2 * G // 1024} kB\n')
        base = {k: v for k, v in os.environ.items() if not k.startswith('AGENT_RUNNER')}
        # each holds ~1.1 GB resident so the slot passes the guard's 1 GB bar
        hog = 'b = bytearray(1200 * 1024 * 1024); import time; time.sleep(60)'
        runs, kids = [], []
        for name in ('p', 'q'):
            home, root = t / 'runs' / name, t / name
            for d in (home / 'merge', home / 's1', root):
                d.mkdir(parents=True)
            gate = subprocess.Popen([sys.executable, '-c', hog], env=base, cwd=str(home / 'merge'))
            slot = subprocess.Popen([sys.executable, '-c', hog], env=base, cwd=str(home / 's1'))
            kids += [gate, slot]
            runs.append((home, root, gate, slot))
        killed = []
        try:
            _t.sleep(2)
            for home, root, gate, slot in runs:
                cfg = types.SimpleNamespace(run={'proc_max_gb': 'auto', 'min_free_mem_gb': 4}, root=root)
                ticks = iter(range(1))

                def nap(_s, ticks=ticks):
                    if next(ticks, None) is None:
                        raise KeyboardInterrupt  # one look, then out of the endless loop
                with mock.patch.object(state, 'SLOTS_DIR', home), mock.patch.object(state, 'C', cfg), \
                        mock.patch.object(WG, 'C', cfg), mock.patch.object(WG, 'SLOTS_DIR', home), \
                        mock.patch.object(WG, 'Path', lambda p: meminfo if p == '/proc/meminfo' else real_path(p)), \
                        mock.patch.object(WG.time, 'sleep', nap), \
                        mock.patch.object(shared_tools, 'prune', lambda: None), \
                        mock.patch.object(shared_tools, 'say_memory', lambda: None), \
                        mock.patch.object(MB, 'budget_dir', lambda: t / 'budget'), \
                        mock.patch.object(WG.os, 'kill', lambda pid, sig: killed.append(pid)), \
                        mock.patch.object(WG, 'test_names', lambda *a: []), \
                        mock.patch.object(WG, 'log', lambda m: None):
                    try:
                        WG.memory_watch()
                    except KeyboardInterrupt:
                        pass
            gates = {r[2].pid for r in runs}
            eq(killed, [runs[0][3].pid], "one guard acts on the spell: run p's slot process alone is ended")
            check(not gates & set(killed), 'no gate process is ended for low memory')
        finally:
            for p in kids:
                p.kill()
                p.wait()


if __name__ == '__main__':
    sys.exit(report([test_memory_guard_gate_and_two_runs, test_low_memory_spell_two_runs_live]))
