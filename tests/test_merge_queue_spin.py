"""B1361: an entry whose gate fails at once (merge_test off: the gate is `true`, so only a conflict fails it) is
held after a few tries, never requeued in a loop."""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import merge_run as R  # noqa: E402


def git(d, *a):
    r = subprocess.run(['git', *a], cwd=str(d), capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r.stdout


def repo():
    top = Path(tempfile.mkdtemp())
    d = top / 'repo'
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    git(d, 'config', 'user.email', 't@t')
    git(d, 'config', 'user.name', 't')
    (d / 'f.txt').write_text('base\n')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    git(d, 'branch', 'task/S1')
    git(d, 'checkout', '-q', 'task/S1')
    (d / 'f.txt').write_text('task\n')
    git(d, 'commit', '-q', '-am', 'S1 work')
    git(d, 'checkout', '-q', 'main')
    (d / 'f.txt').write_text('main\n')
    git(d, 'commit', '-q', '-am', 'main moved')  # task/S1 now conflicts with main itself, no stack at all
    return top, d


def t_stack_hold_with_nothing_ahead():
    """The cause: a 'conflicts with the stack' entry with no stack left was requeued at once, again and again."""
    top, d = repo()
    logs = []
    q = R.QueueRun(d, 'main', lambda *a: 'true', size=1, root=top / 'gates', can_start=lambda: True, log=logs.append)
    back = []
    q.requeue = back.append
    q.why['S1'] = 'its gate failed'
    q.out['S1'] = 'the gate could not run: task/S1 conflicts with the stack (CONFLICT)'
    for _ in range(4):
        q.hold_for_stack('S1')
    check(len(back) <= 1, 'requeued at most once with no stack ahead', back)
    check('S1' in q.results, 'then held out of the queue with its why', q.results)
    eq(sum('S1' in l and 'no stack' in l for l in logs), 1, 'the run log says why once')


def t_guard_parks_a_spinning_entry():
    """The guard: a repair that always says True; the entry is parked after 3 evictions, with the gate output."""
    top, d = repo()
    logs, repairs = [], []
    q = R.QueueRun(d, 'main', lambda *a: 'true', size=1, root=top / 'gates', can_start=lambda: True,
                   log=logs.append, repair=lambda t, why: repairs.append(t) or True,
                   settings=lambda: {'merge_test': False})
    q.add('S1')
    end = time.time() + 120
    while time.time() < end and 'S1' not in q.results and len(repairs) < 20:
        q.tick()
        time.sleep(0.02)
    check('S1' in q.results, 'parked, not requeued in a loop', (repairs, logs[-5:]))
    check(len(repairs) <= 3, 'at most 3 tries', len(repairs))
    check('conflicts' in (q.results.get('S1') or ''), 'its why holds the gate output', q.results.get('S1'))
    eq(sum('S1' in l and 'evicted 3 times' in l for l in logs), 1, 'the run log says so once')


if __name__ == '__main__':
    sys.exit(report([fn for name, fn in list(globals().items()) if name.startswith('t_')]))
