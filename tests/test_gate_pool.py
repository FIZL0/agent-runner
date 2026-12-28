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


def t_limit_pause():
    """B1173: a usage-limit pause stops a running gate; lifting it runs the gate again, once."""
    root = Path(tempfile.mkdtemp())
    runs = root / 'runs'
    cmd = lambda e, d: f'echo x >> {runs}; sleep 30'  # noqa: E731
    p = G.GatePool(root, cmd, size=2, can_start=lambda: True)
    p.start('a')
    time.sleep(0.3)
    t = time.time()
    eq(p.pause('usage limit'), ['a'], 'the pause stops the running gate')
    eq(p.result('a', 10).status, 'paused', 'its result is paused, not a fail')
    check(time.time() - t < 5, 'it stops at once')
    eq(p.start('b'), None, 'no gate starts while paused')
    eq(p.resume(), ['a'], 'lifting the pause gives back the paused entry once')
    eq(p.resume(), [], 'and only once')
    p.start('a')
    time.sleep(0.5)
    eq(runs.read_text().count('x'), 2, 'the gate ran again once')
    p.cancel('a')
    q = G.GatePool(root, lambda e, d: 'sleep 30', size=1, can_start=lambda: True)
    check(q.timeout and q.timeout <= 3 * 3600, 'every gate has a time cap by default')
    q2 = G.GatePool(root, lambda e, d: 'sleep 30', size=1, can_start=lambda: True, timeout=0.5)
    q2.start('slow')
    eq(q2.result('slow', 10).status, 'fail', 'a gate past its cap ends as a fail')


def t_queue_pause():
    """B1185 (was B1173): the merge queue's gates go on while the limits hold: a gate needs no model."""
    import subprocess
    from agent_runner import merge_run as MR
    repo = Path(tempfile.mkdtemp()) / 'repo'
    repo.mkdir()
    for c in (['init', '-q', '-b', 'main'], ['config', 'user.email', 'a@b'], ['config', 'user.name', 'a'],
              ['commit', '-q', '--allow-empty', '-m', 'init'], ['branch', 'task/T1']):
        subprocess.run(['git', *c], cwd=repo, check=True)
    held = [False]
    q = MR.QueueRun(repo, 'main', lambda t, d, s, f: 'sleep 30', size=1, can_start=lambda: True,
                    log=lambda s: None, limits=lambda: held[0])
    q.add('T1')
    q.tick()
    time.sleep(0.5)
    eq(q.pool.running(), ['T1'], 'the gate runs')
    held[0] = True
    q.tick()
    q.tick()
    eq(q.pool.running(), ['T1'], 'a usage limit does not stop it')
    check(not q.state()['entries'][0].get('paused'), 'the run state does not say paused')
    q.pool.cancel('T1')


def t_repair_waits():
    """B1175: a merge-queue repair waits out the usage-limit pause, polling, then goes on."""
    held = [True, True, False]
    sleeps = []
    G.wait_limits(lambda: held.pop(0), sleep=sleeps.append)
    eq(len(sleeps), 2, 'waits while paused, returns once the limits reset')
    G.wait_limits(lambda: False, sleep=sleeps.append)
    eq(len(sleeps), 2, 'no pause: no wait')


def t_limits_marks():
    """T159: limits_paused reads cap_hold's real `<tid>.suspended` marks: a future `until` pauses, a past or
    broken one does not (the live run page's 'paused' hangs on this)."""
    import json
    from agent_runner import state
    d = Path(tempfile.mkdtemp())

    class _C:
        def notes(self, *parts):
            return d.joinpath(*parts)
    old, state.C = state.C, _C()
    try:
        eq(G.limits_paused(), False, 'no marks: not paused')
        (d / 'X1.suspended').write_text(json.dumps({'until': time.time() - 60}), encoding='utf-8')
        (d / 'X2.suspended').write_text('not json', encoding='utf-8')
        eq(G.limits_paused(), False, 'a past or broken mark: not paused')
        (d / 'X3.suspended').write_text(json.dumps({'until': time.time() + 600}), encoding='utf-8')
        eq(G.limits_paused(), True, 'a mark until the future: paused')
    finally:
        state.C = old


def t_pause_timeout():
    """F820: a gate held by pause (SIGSTOP) longer than its timeout, then continued, still passes; one that
    runs too long unpaused still times out."""
    import os
    import signal
    from agent_runner import pause_hold as PH
    root = Path(tempfile.mkdtemp())
    p = G.GatePool(root, lambda e, d: 'sleep 1.5', size=1, can_start=lambda: True, timeout=3)
    p.start('held')
    time.sleep(0.3)
    pid = p.gates[0].proc.pid
    PH.started(time.time())
    os.killpg(pid, signal.SIGSTOP)
    time.sleep(4)  # held past the 3 s timeout
    os.killpg(pid, signal.SIGCONT)
    PH.ended()
    r = p.result('held', 15)
    eq(r and r.status, 'pass', 'a gate held past its timeout, then continued, passes')
    q = G.GatePool(root, lambda e, d: 'sleep 30', size=1, can_start=lambda: True, timeout=1)
    q.start('slow')
    r = q.result('slow', 15)
    check(r and r.status == 'fail' and 'gate timed out' in r.output, 'an unpaused gate past its timeout times out')


def t_gate_trim():
    """B1245: an over-cap idle gate is trimmed before its next gate and in the low-disk clean; a running gate is
    left alone; gates above the pool's size are cleaned."""
    root = Path(tempfile.mkdtemp())
    for n in (1, 2, 4, 5):
        (root / f'gate{n}').mkdir()
        (root / f'gate{n}' / '.git').write_text('gitdir: x')
    hits = []
    trim = lambda d, what, why: hits.append((d.name, bool(why))) or True  # noqa: E731
    p = G.GatePool(root, lambda e, d: 'sleep 30' if e == 'slow' else 'exit 0', size=3, can_start=lambda: True,
                   trim=trim)
    p.start('fast')
    eq(p.result('fast', 10).status, 'pass', 'the gate ran')
    check(('gate1', False) in hits, 'gate1 is held to the cap before its gate')
    check(('gate4', True) in hits and ('gate5', True) in hits, 'gates above gates_max are cleaned')
    hits.clear()
    p.start('slow')  # on gate1 again
    time.sleep(0.3)
    hits.clear()
    got = G.clean_gates(root, 'low disk', trim)
    check(('gate2', True) in hits, 'the idle gate2 is cleaned when the disk is low')
    check(not any(h[0] == 'gate1' for h in hits), 'the running gate1 is left alone')
    check('gate4' in got and 'gate5' in got, 'the extra gates are cleaned too')
    eq(p.running(), ['slow'], 'the cleaned gates are free again')
    p.cancel('slow')


sys.exit(report([t_side_by_side, t_cancel, t_flake, t_limit_pause, t_queue_pause, t_repair_waits, t_limits_marks,
                 t_pause_timeout, t_gate_trim]))
