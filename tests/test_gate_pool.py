"""F767c: the gate pool (agent_runner/gate_pool.py) with fake gate commands."""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import gate_pool as G  # noqa: E402


def t_side_by_side():
    root = Path(tempfile.mkdtemp())
    # each gate writes a start mark, waits for both marks, so they pass only when run at once
    cmd = lambda e, d: f'touch {root}/{e}.on; for i in $(seq 100); do [ -e {root}/a.on ] && [ -e {root}/b.on ] && exit 0; sleep 0.05; done; exit 1'  # noqa: E731
    p = G.GatePool(root, cmd, size=3, can_start=lambda: True)
    eq([p.start('a'), p.start('b')], [1, 2], 'two entries start on gate1 and gate2')
    eq(sorted(p.running()), ['a', 'b'], 'both run')
    eq([p.result('a', 10).status, p.result('b', 10).status], ['pass', 'pass'], 'N gates ran side by side')
    check((root / 'gate1').is_dir() and (root / 'gate2').is_dir(), 'kept gate worktrees gate1, gate2')
    q = G.GatePool(root, cmd, size=1, can_start=lambda: True)
    q.start('x')
    eq(q.start('y'), None, 'no free gate: not started')
    q.cancel('x')
    r = G.GatePool(root, lambda e, d: 'sleep 1', size=3, can_start=lambda: False)
    eq([r.start('a'), r.start('b')], [1, None], 'memory short: only the first gate runs')
    check(G.gates_max() >= 1, 'gates_max has a default')


def t_cancel():
    root = Path(tempfile.mkdtemp())
    p = G.GatePool(root, lambda e, d: 'sleep 30', size=2, can_start=lambda: True)
    p.start('slow')
    time.sleep(0.3)
    t = time.time()
    check(p.cancel('slow'), 'cancel finds the entry')
    eq(p.result('slow', 10).status, 'cancelled', 'cancel stops the gate')
    check(time.time() - t < 5, 'it stops at once')
    eq(p.running(), [], 'the gate is free again')


def t_flake():
    root = Path(tempfile.mkdtemp())
    filed = []
    # the gate fails test_x (and test_y); alone, test_x passes, test_y fails
    gate = lambda e, d: 'echo "FAILED: test_x"; exit 1' if e != 'red' else 'echo "FAILED: test_y"; exit 1'  # noqa: E731
    retest = lambda names: 'exit 0' if names == ['test_x'] else 'exit 1'  # noqa: E731
    p = G.GatePool(root, gate, size=2, failures=r'^FAILED: (\S+)', retest=retest,
                   file_flake=lambda n, e: filed.append((n, e)), can_start=lambda: True)
    p.start('e1')
    r = p.result('e1', 10)
    eq((r.status, r.flakes), ('pass', ['test_x']), 'a flake passes on rerun and does not fail the entry')
    p.start('e2')
    p.result('e2', 10)
    eq(filed, [('test_x', 'e1')], 'the flake is filed once')
    p.start('red')
    r = p.result('red', 10)
    eq((r.status, r.failed), ('fail', ['test_y']), 'a test failing alone too fails the entry')


def t_until_green():
    """F813: repair rounds go on until the gate passes, each told why the last one failed; a decision stops them."""
    seen = []

    def attempt(n, why):
        seen.append(why)
        return None if n == 3 else f'still red {n}'
    eq(G.until_green(attempt, rounds=8), (None, 3), 'green on the third round: not parked after one')
    eq(seen, ['', 'still red 1', 'still red 2'], 'each round gets the last failure')
    eq(G.until_green(lambda n, w: 'red', rounds=2), ('red', 2), 'the cap ends it with the last why')
    eq(G.until_green(lambda n, w: G.ASK + 'pick one', rounds=5), (G.ASK + 'pick one', 1), 'a decision stops at once')
    check(G.repair_rounds_max() >= 1, 'repair_rounds has a default')


sys.exit(report([t_side_by_side, t_cancel, t_flake, t_until_green]))
