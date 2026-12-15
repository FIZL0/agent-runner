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


def t_run_drives_queue():
    """F767d1: a loop.Run hands finished tasks to the run's QueueRun (merge.merge -> merge_run.tries): they gate in
    the gate pool and land on main through land.land, recorded (ticked); a failing gate with no repair parks."""
    d = run_project(repair=False)
    files = git(d, 'ls-files').split()
    check('q1.txt' in files and 'q3.txt' in files, 'Q1 and Q3 landed on main through the queue')
    check('BROKEN' not in files, 'Q2, failing its gate, did not land')
    branches = git(d, 'branch', '--format=%(refname:short)').split()
    check('task/Q1' not in branches and 'task/Q3' not in branches, 'the landed tasks\' branches are gone (recorded)')
    check(any(b.startswith('wip/Q2') for b in branches), 'Q2 parked as wip/Q2 (no repair: repair_merges off)')
    eq(git(d, 'status', '--porcelain').strip(), '', 'the main checkout is clean')
    said = (d / '.runner/run.log').read_text(encoding='utf-8')
    check('crashed' not in said, 'no merge thread crashed', said[-600:])
    check('Q2: not merged, parked as wip/Q2 — its gate failed' in said, 'Q2\'s park says its gate failed')


def t_run_repair_requeues():
    """F767d1: in the run, a failed gate goes to a repair session (merge.repair_merge, faked: it commits the fix);
    the repaired task/<ID> goes back in the queue and lands after the others."""
    from agent_runner import merge as M

    def fake_repair(tid, branch, cwd, riders=(), base=''):
        git(cwd, 'rm', '-q', 'BROKEN')
        git(cwd, 'commit', '-q', '-m', f'{tid}: repair')
        return None

    real, M.repair_merge = M.repair_merge, fake_repair
    real_held, M.agent_held = M.agent_held, lambda: ''
    try:
        d = run_project(repair=True)
    finally:
        M.repair_merge, M.agent_held = real, real_held
    files = git(d, 'ls-files').split()
    check('q1.txt' in files and 'q3.txt' in files and 'q2.txt' in files, 'all three landed, Q2 after its repair')
    check('BROKEN' not in files, 'what landed of Q2 is its repair')
    said = (d / '.runner/run.log').read_text(encoding='utf-8')
    check('Q2: repaired; back in the queue, at the back' in said, 'the repaired one went back in the queue', said[-600:])
    landed = [l.split(': ')[0].split()[-1] for l in said.splitlines() if l.endswith('landed on main')]
    eq(landed[-1:], ['Q2'], 'and landed last')


def t_repair_says_mains_own_holds():
    """B1170: a repair session that commits nothing and says the failure is main's own holds the entry for the
    critical fix (filed on main's plan), like a red main: not parked, no failed try."""
    from agent_runner import merge as M, red_queue

    calls = []

    def fake_repair(tid, branch, cwd, riders=(), base=''):
        calls.append(tid)
        if len(calls) == 1:
            M.C.notes('fixer.log').write_text('=== repair\nit fails on main too.\nMAIN: check.py\n', encoding='utf-8')
            return f'the repair session committed nothing; its reason is in {M.C.notes("fixer.log")}'
        git(cwd, 'rm', '-q', 'BROKEN')
        git(cwd, 'commit', '-q', '-m', f'{tid}: repair')
        return None

    held = []
    real, M.repair_merge = M.repair_merge, fake_repair
    real_held, M.agent_held = M.agent_held, lambda: ''
    real_wait, red_queue.wait_fix = red_queue.wait_fix, lambda tid, fix, branch, poll=None: held.append((tid, fix))
    try:
        d = run_project(repair=True, name='mainsown')
    finally:
        M.repair_merge, M.agent_held, red_queue.wait_fix = real, real_held, real_wait
    eq([t for t, _ in held], ['Q2'], 'Q2 was held for a fix')
    branches = git(d, 'branch', '--list').split()
    check(not any(b.startswith('wip/Q2') for b in branches), 'Q2 not parked')
    todo = git(d, 'show', 'main:plan/TODO.md')
    check(held and f'**{held[0][1]}**' in todo and '`check.py`' in todo, 'the critical fix is filed on main', todo)
    check('q2.txt' in git(d, 'ls-files').split(), 'Q2 landed once back in the queue')


def run_project(repair: bool, name: str = '', changelog: bool = False) -> Path:
    from unittest import mock
    from agent_runner import loop, state as RR
    top = Path(tempfile.mkdtemp())
    d = top / (name or ('repaired' if repair else 'parked'))  # the test's run home is by repo name: one each
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    (d / 'plan').mkdir()
    (d / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n' + ''.join(
        f'- [ ] **{t}** {t} work\n' for t in ('Q1', 'Q2', 'Q3')), encoding='utf-8')
    (d / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (d / 'check.py').write_text('import os, sys\nsys.exit(1 if os.path.exists("BROKEN") else 0)\n')
    (d / 'runner.toml').write_text(
        f'[run]\ntest = "python3 check.py"\nmin_free_gb = 0\nremote = false\n'
        f'repair_merges = {"true" if repair else "false"}\n'
        + ('joinable = ["CHANGELOG.md"]\n' if changelog else '') +
        f'merge_queue = true\nhome = "{(top / "home").as_posix()}"\n', encoding='utf-8')
    (d / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    if changelog:
        (d / 'CHANGELOG.md').write_text('# Changes\n\n## Unreleased\n\n', encoding='utf-8')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    cl = lambda t: {'CHANGELOG.md': f'# Changes\n\n## Unreleased\n\n- {t} work\n'} if changelog else {}  # noqa: E731
    task(d, 'Q1', {'q1.txt': 'ok\n', **cl('Q1')})
    task(d, 'Q2', {'BROKEN': 'x\n', 'q2.txt': 'ok\n', **cl('Q2')})
    task(d, 'Q3', {'q3.txt': 'ok\n'})
    RR.init(d)
    run = loop.Run(mock.Mock(), 1, False, 'main', '', 30, 20, 5)
    for t in ('Q1', 'Q2', 'Q3'):
        run.merge_in(t, 0, '(unknown)')
    for th in run.merging:
        th.join(240)
    check(not any(th.is_alive() for th in run.merging), 'every merge thread ended')
    return d


def t_repair_until_green():
    """F813: a task whose gate fails a test and whose changelog line conflicts ends merged, not parked: the
    changelog is joined, and a repair round that rewrote the merge is redone on top until the gate passes."""
    from agent_runner import merge as M
    calls = []

    def fake_repair(tid, branch, cwd, riders=(), base=''):
        calls.append(tid)
        if calls.count('Q2') == 1 and tid == 'Q2':  # the first round rewrites the merge: given up on before F813
            git(cwd, 'checkout', '-q', '--detach', 'HEAD~1')
            git(cwd, 'commit', '-q', '--allow-empty', '-m', 'rewritten')
            return 'the repair session rewrote the merge instead of committing on top; see fixer.log'
        if (Path(cwd) / 'BROKEN').exists():
            git(cwd, 'rm', '-q', 'BROKEN')
        git(cwd, 'commit', '-q', '--allow-empty', '-m', f'{tid}: repair')
        return None

    real, M.repair_merge = M.repair_merge, fake_repair
    real_held, M.agent_held = M.agent_held, lambda: ''
    try:
        d = run_project(repair=True, name='untilgreen', changelog=True)
    finally:
        M.repair_merge, M.agent_held = real, real_held
    check(calls.count('Q2') >= 2, 'Q2 got a second repair round after the first rewrote the merge', calls)
    files = git(d, 'ls-files').split()
    check('q1.txt' in files and 'q2.txt' in files and 'BROKEN' not in files, 'Q1 and Q2 landed, Q2 with its repair')
    check(not any(b.startswith('wip/') for b in git(d, 'branch', '--list').split()), 'nothing parked')
    cl = git(d, 'show', 'main:CHANGELOG.md')
    check('- Q1 work' in cl and '- Q2 work' in cl, 'both changelog lines kept', cl)


sys.exit(report([t_repair_until_green, t_five_in_order, t_failing_middle_repaired, t_red_main_and_release, t_restart_and_flag,
                 t_run_drives_queue, t_run_repair_requeues, t_repair_says_mains_own_holds]))
