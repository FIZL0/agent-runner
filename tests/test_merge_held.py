"""B1379: a merge queue entry held by its after: task is never held silently, nor for ever by a stale branch."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import merge_run as R  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402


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
    (d / 'README').write_text('x\n')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    return top, d


def task(d, tid, files):
    git(d, 'branch', f'task/{tid}', 'main')
    git(d, 'checkout', '-q', f'task/{tid}')
    for f, s in files.items():
        (d / f).write_text(s)
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', f'{tid} work')
    git(d, 'checkout', '-q', 'main')


def gate(top):
    return lambda tid, d, suites, full: 'true'


def queue(top, d, after, said):
    old = R.after_ids
    R.after_ids = lambda tid: after.get(tid, ())
    q = R.QueueRun(d, 'main', gate(top), size=1, root=top / 'gates', can_start=lambda: True, log=said.append)
    return q, old


def t_stale_branch_does_not_hold():
    """agent-lab T39 (after: T27) joined the queue 1 of 1, later tasks landed past it within minutes and it sat
    there 135 h, no line saying why, until a restart. Its dependency was ticked with no commits of its own; a task
    branch of it left at (or behind) main holds nothing that can still come. The entry lands, and the log says why."""
    top, d = repo()
    git(d, 'branch', 'task/H7a', 'main')  # the dependency's branch, no commits of its own
    task(d, 'H7', {'H7.txt': 'ok\n'})
    task(d, 'H8', {'H8.txt': 'ok\n'})
    said = []
    q, old = queue(top, d, {'H7': ('H7a',)}, said)
    try:
        q.add('H7')
        q.add('H8')
        check(q.run_until_empty(60), 'the queue emptied', q.state())
        eq(sorted(q.landed), ['H7', 'H8'], 'both landed, the one queued first too')
        check(any('H7a' in s and 'nothing of its own' in s for s in said), 'the log says why it did not wait', said)
    finally:
        R.after_ids = old


def t_held_entry_says_so():
    """An entry held by a dependency that can still come (its branch has commits) stays, and the log says what
    it waits for, once, when it joins."""
    top, d = repo()
    task(d, 'H9a', {'H9a.txt': 'ok\n'})
    task(d, 'H9', {'H9.txt': 'ok\n'})
    said = []
    q, old = queue(top, d, {'H9': ('H9a',)}, said)
    try:
        q.add('H9')
        for _ in range(3):
            q.tick()
        eq([e['id'] for e in q.state()['entries']], ['H9'], 'it keeps its place')
        lines = [s for s in said if 'H9' in s and 'waits for H9a' in s]
        eq(len(lines), 1, f'one line says what it waits for: {said}')
    finally:
        q.pool.cancel('H9') if 'H9' in q.pool.running() else None
        R.after_ids = old


sys.exit(report([t_stale_branch_does_not_hold, t_held_entry_says_so]))
