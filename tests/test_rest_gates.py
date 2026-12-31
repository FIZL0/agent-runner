"""B1362a: a paused run starts no gate and ends the running ones; a run held only by the usage limits gates on."""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import gate_pool as G  # noqa: E402
from agent_runner import state  # noqa: E402


def t_paused():
    root = Path(tempfile.mkdtemp())
    p = G.GatePool(root, lambda e, d: 'sleep 30', size=2, can_start=lambda: True)
    eq(p.start('a'), 1, 'a gate starts while the run goes on')
    time.sleep(0.3)
    state.PAUSED[0] = True
    try:
        t = time.time()
        r = p.result('a', 10)
        check(r is not None and r.status == 'paused', f'the pause ends the running gate (got {r and r.status})')
        check(time.time() - t < 8, 'it ends soon after the pause')
        eq(p.start('b'), None, 'no gate starts while the run is paused')
        G.wait_limits(limits=lambda: False, sleep=lambda s: state.PAUSED.__setitem__(0, False))
        check(not state.PAUSED[0], 'a repair waits while the run is paused')
    finally:
        state.PAUSED[0] = False
    eq(sorted(p.resume()), ['a'], 'the stopped gate is given back on resume')
    eq(p.start('a'), 1, 'and runs again')
    p.cancel('a')


def t_usage_held():
    root = Path(tempfile.mkdtemp())
    p = G.GatePool(root, lambda e, d: 'true', size=1, can_start=lambda: True)
    orig = G.limits_paused
    G.limits_paused = lambda: True
    try:
        eq(p.start('a'), 1, 'a gate starts while only the usage limits hold the run')
        eq(p.result('a', 10).status, 'pass', 'and finishes')
    finally:
        G.limits_paused = orig


sys.exit(report([t_paused, t_usage_held]))
