"""F767e: a release in the merge queue is an ordinary entry with the full gate and holds no other merge."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import autorelease, merge_run as R, sched  # noqa: E402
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


def landed_order(d):
    return [l.split(':')[0] for l in git(d, 'log', '--first-parent', '--format=%s', 'main').splitlines()
            if l.endswith('merged by the queue')][::-1]


def t_release_and_two_tasks_land():
    top, d = repo()
    task(d, 'A1', {'a.txt': 'a\n'})
    task(d, 'V9', {'CHANGELOG.md': '## 1.0\n', 'v.txt': '1.0\n'})
    task(d, 'B2', {'b.txt': 'b\n'})
    (top / 'on').mkdir()
    fulls = {}

    def gate(tid, wd, suites, full):
        fulls[tid] = full
        return f'touch {top}/on/{tid}; ls {top}/on | wc -l >> {top}/peak; sleep 0.5; rm -f {top}/on/{tid}'

    q = R.QueueRun(d, 'main', gate, size=3, root=top / 'gates', can_start=lambda: True, log=lambda s: None)
    for t in ('A1', 'V9', 'B2'):
        q.add(t)
    check(q.run_until_empty(60), 'the queue empties: none waits on the release')
    eq(q.landed, ['A1', 'V9', 'B2'], 'all three land in queue order, the release among them')
    eq(landed_order(d), ['A1', 'V9', 'B2'], 'main holds them in that order')
    peak = max(int(x) for x in (top / 'peak').read_text().split())
    check(peak >= 2, f'the release gated beside the tasks (peak {peak})')
    check(fulls.get('V9') is True, 'the release runs the full gate')
    git(d, 'log', '-1')


def t_bump_only_release_runs_no_suite():
    """B1187: a release that only bumps the version and CHANGELOG gets B1099's short gate, not the whole one."""
    top, d = repo()
    (d / 'agent_runner').mkdir()
    (d / 'agent_runner' / '__init__.py').write_text('__version__ = "1.0.0"\n')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'pkg')
    task(d, 'V7', {'CHANGELOG.md': '## 1.0.1\n', 'agent_runner/__init__.py': '__version__ = "1.0.1"\n'})
    task(d, 'V8', {'CHANGELOG.md': '## 1.0.2\n', 'agent_runner/__init__.py': '__version__ = "1.0.2"\nX = 1\n'})
    cmds = {}

    def gate(tid, wd, suites, full):
        cmds[tid] = full
        return 'true'

    q = R.QueueRun(d, 'main', gate, size=1, root=top / 'gates', can_start=lambda: True, log=lambda s: None)
    eq(q._cmd('V7', d), 'true', 'a version+CHANGELOG-only release runs no suite')
    check('V7' not in cmds, 'and the whole gate is not asked for')
    q._cmd('V8', d)
    check(cmds.get('V8') is True, 'a release that changes code still runs the full gate')


def t_holds_and_cut():
    check(sched.release_queued(), 'the merge queue is on by default: a release holds no merge')
    check(autorelease.release_cut_now(), 'an auto release is cut, waiting on no open task')
    sched.RELEASE_READY['V1'] = 0.0
    sched.MERGE.acquire()
    try:
        sched.mark_ready_releases(None, set(), '')
    finally:
        sched.MERGE.release()
    eq(sched.RELEASE_READY, {}, 'no release is marked to hold the merges behind it')


sys.exit(report([t_release_and_two_tasks_land, t_bump_only_release_runs_no_suite, t_holds_and_cut]))
