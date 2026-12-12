"""F767d: the merge queue in the run (agent_runner/merge_run.py) on temp repos with fake gates."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import merge_run as R  # noqa: E402


def git(d, *a):
    r = subprocess.run(['git', *a], cwd=str(d), capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r.stdout


def repo(main_files=None):
    top = Path(tempfile.mkdtemp())
    d = top / 'repo'
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    git(d, 'config', 'user.email', 't@t')
    git(d, 'config', 'user.name', 't')
    (d / 'README').write_text('x\n')
    for f, s in (main_files or {}).items():
        (d / f).write_text(s)
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    return top, d


def task(d, tid, files, rm=()):
    git(d, 'branch', f'task/{tid}', 'main')
    git(d, 'checkout', '-q', f'task/{tid}')
    for f, s in files.items():
        (d / f).write_text(s)
    for f in rm:
        git(d, 'rm', '-q', f)
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', f'{tid} work')
    git(d, 'checkout', '-q', 'main')


def gate(top):
    on = top / 'on'
    on.mkdir()
    # count the gates running at once; fail when the tree holds a bug or a red main
    return lambda tid, d, suites, full: (
        f'touch {on}/{tid}; ls {on} | wc -l >> {top}/peak; sleep 0.6; rm -f {on}/{tid}; '
        f'! grep -rqs bug --include=*.txt . && test ! -e red')


def landed_order(d):
    return [l.split(':')[0] for l in git(d, 'log', '--first-parent', '--format=%s', 'main').splitlines()
            if l.endswith('merged by the queue')][::-1]


def t_five_in_order():
    top, d = repo()
    ids = ['T1', 'T2', 'T3', 'T4', 'T5']
    for t in ids:
        task(d, t, {f'{t}.txt': 'ok\n'})
    q = R.QueueRun(d, 'main', gate(top), size=3, root=top / 'gates', can_start=lambda: True, log=lambda s: None)
    for t in ids:
        q.add(t)
    check(q.run_until_empty(60), 'the queue empties')
    eq(q.landed, ids, '5 finished tasks land in queue order')
    eq(landed_order(d), ids, 'main has them in that order')
    peak = max(int(x) for x in (top / 'peak').read_text().split())
    eq(peak, 3, '3 gates ran at once')


def t_failing_middle_repaired():
    top, d = repo()
    ids = ['T1', 'T2', 'T3', 'T4', 'T5']
    for t in ids:
        task(d, t, {f'{t}.txt': 'bug\n' if t == 'T3' else 'ok\n'})
    repaired = []

    def repair(tid, why):
        git(d, 'checkout', '-q', f'task/{tid}')
        (d / f'{tid}.txt').write_text('fine\n')
        git(d, 'commit', '-q', '-am', f'{tid} repair')
        git(d, 'checkout', '-q', 'main')
        repaired.append(tid)
        return True

    q = R.QueueRun(d, 'main', gate(top), size=3, root=top / 'gates', repair=repair,
                   can_start=lambda: True, log=lambda s: None)
    for t in ids:
        q.add(t)
    check(q.run_until_empty(60), 'the queue empties')
    eq(repaired, ['T3'], 'the failing middle one went to a repair')
    eq(q.landed, ['T1', 'T2', 'T4', 'T5', 'T3'], 'the repaired one lands last, the others in order')
    eq((d / 'T3.txt').read_text(), 'fine\n', 'its repair is what landed')


def t_red_main_and_release():
    top, d = repo({'red': 'main fails\n'})
    task(d, 'A1', {'A1.txt': 'ok\n'})
    task(d, 'V9', {'VERSION.txt': '1.0\n'})
    task(d, 'B7', {}, rm=['red'])  # the fix of the red main: critical
    q = R.QueueRun(d, 'main', gate(top), size=3, root=top / 'gates', urgent=lambda t: t == 'B7',
                   can_start=lambda: True, log=lambda s: None)
    for t in ['A1', 'V9', 'B7']:
        q.add(t)
    eq(q.queue.order(), ['B7', 'A1', 'V9'], 'the red main\'s fix is first in the queue')
    check(q.run_until_empty(60), 'nothing waits on the red main or the release')
    eq(q.landed, ['B7', 'A1', 'V9'], 'all land: the fix, then the task, then the release')


def t_restart_and_flag():
    check(not R.restart_holds(None, False), 'no restart due: no hold')
    check(not R.restart_holds(0, True, now=10 ** 9), 'an empty queue: the restart goes, nothing held')
    check(not R.restart_holds(100, False, now=101), 'a fresh restart waits for the queue, holding nobody')
    check(R.restart_holds(100, False, now=100 + R.RESTART_WAIT), 'after restart_wait it stops new merges')
    check(R.on(), 'the merge queue is on by default')


sys.exit(report([t_five_in_order, t_failing_middle_repaired, t_red_main_and_release, t_restart_and_flag]))
