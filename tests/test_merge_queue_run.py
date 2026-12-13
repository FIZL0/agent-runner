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
            if l.endswith(('merged by the queue', 'queued merge'))][::-1]  # B1135: the tested commit lands as built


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


def t_run_conflict_goes_to_fix():
    """B1135: a queued task that conflicts with main (Q1, landed first, wrote the same line) goes to a fix session
    (merge.fix_merge: resolve, then commit), never to the repair session meant for a failed gate; and it lands."""
    from agent_runner import merge as M
    fixed, repaired = [], []

    def fake_fix(tid, branch, files, cwd, start='', ref=''):
        fixed.append((tid, list(files)))
        (cwd / 'shared.txt').write_text('both\n')
        git(cwd, 'add', '-A')
        git(cwd, 'commit', '-q', '--no-edit')
        return None

    def fake_repair(tid, branch, cwd, riders=(), base=''):
        repaired.append(tid)
        return 'the repair session committed nothing'

    real = M.fix_merge, M.repair_merge, M.agent_held
    M.fix_merge, M.repair_merge, M.agent_held = fake_fix, fake_repair, lambda: ''
    try:
        d = run_project(repair=True, tasks={'Q1': {'shared.txt': 'one\n'}, 'Q2': {'shared.txt': 'two\n'},
                                            'Q3': {'q3.txt': 'ok\n'}}, name='conflict')
    finally:
        M.fix_merge, M.repair_merge, M.agent_held = real
    said = (d / '.runner/run.log').read_text(encoding='utf-8')
    # Q1 and Q2 write the same line; whichever the queue takes second is the one that conflicts
    check(len(fixed) == 1 and fixed[0][0] in ('Q1', 'Q2'), 'the conflicting task went to a fix session', fixed)
    eq(repaired, [], 'and not to a repair session')
    eq((d / 'shared.txt').read_text(), 'both\n', 'its fixed merge landed on main')
    check(f'task/{fixed[0][0] if fixed else "Q2"}' not in git(d, 'branch', '--format=%(refname:short)').split(),
          'the fixed task recorded as landed')


def t_run_rewritten_repair_taken():
    """B1135: a repair that rewrote the merge instead of committing on top is still taken, and lands when it passes."""
    from agent_runner import merge as M

    def fake_repair(tid, branch, cwd, riders=(), base=''):
        git(cwd, 'reset', '-q', '--soft', 'HEAD~1')
        git(cwd, 'rm', '-q', '--cached', 'BROKEN')
        (cwd / 'BROKEN').unlink()
        git(cwd, 'commit', '-q', '-m', f'{tid}: redone')
        return 'the repair session rewrote the merge instead of committing on top; see fixer.log'

    real, M.repair_merge = M.repair_merge, fake_repair
    real_held, M.agent_held = M.agent_held, lambda: ''
    try:
        d = run_project(repair=True, name='rewritten')
    finally:
        M.repair_merge, M.agent_held = real, real_held
    files = git(d, 'ls-files').split()
    said = (d / '.runner/run.log').read_text(encoding='utf-8')
    check('q2.txt' in files and 'BROKEN' not in files, 'the rewritten repair of Q2 landed', said[-1500:])


CHANGELOG = '# Changelog\n\n## Unreleased\n\n'
TODO = '# TODO\n\n### Next\n\n' + ''.join(f'- [ ] **{t}** {t} work\n' for t in ('Q1', 'Q2', 'Q3'))


def t_run_records_joined():
    """B1135: 3 queued tasks each adding a changelog line and ticking its task land with no conflict and no
    session (the old path's join and the task list's merge driver, not a raw git merge)."""
    from agent_runner import merge as M
    sessions = []
    real = M.fix_merge, M.repair_merge, M.agent_held
    M.fix_merge = lambda tid, *a, **k: sessions.append(('fix', tid)) or 'no'
    M.repair_merge = lambda tid, *a, **k: sessions.append(('repair', tid)) or 'no'
    M.agent_held = lambda: ''
    tasks = {t: {'CHANGELOG.md': CHANGELOG + f'- Added: {t} thing\n', f'{t}.txt': 'ok\n',
                 'plan/TODO.md': TODO.replace(f'- [ ] **{t}**', f'- [x] **{t}**')} for t in ('Q1', 'Q2', 'Q3')}
    try:
        d = run_project(repair=True, tasks=tasks, name='records')
    finally:
        M.fix_merge, M.repair_merge, M.agent_held = real
    said = (d / '.runner/run.log').read_text(encoding='utf-8')
    check(sessions == [], 'no fix or repair session', [sessions, said[-1500:]])
    log = (d / 'CHANGELOG.md').read_text(encoding='utf-8')
    check(all(f'- Added: {t} thing' in log for t in ('Q1', 'Q2', 'Q3')), 'every changelog line landed', log)
    files = git(d, 'ls-files').split()
    check(all(f'{t}.txt' in files for t in ('Q1', 'Q2', 'Q3')), 'all three landed', said[-1500:])
    plan = (d / 'plan/TODO.md').read_text(encoding='utf-8') + (d / 'plan/DONE.md').read_text(encoding='utf-8')
    check('- [ ]' not in plan and '<<<<' not in plan, 'every task ticked, no conflict marks', plan)


def run_project(repair: bool, tasks: dict | None = None, name: str = '') -> Path:
    from unittest import mock
    from agent_runner import loop, runner as RR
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
        f'merge_queue = true\njoinable = ["CHANGELOG.md"]\nhome = "{(top / "home").as_posix()}"\n', encoding='utf-8')
    (d / 'CHANGELOG.md').write_text(CHANGELOG, encoding='utf-8')
    (d / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    tasks = tasks or {'Q1': {'q1.txt': 'ok\n'}, 'Q2': {'BROKEN': 'x\n', 'q2.txt': 'ok\n'}, 'Q3': {'q3.txt': 'ok\n'}}
    for t, files in tasks.items():
        task(d, t, files)
    RR.init(d)
    run = loop.Run(mock.Mock(), 1, False, 'main', '', 30, 20, 5)
    for t in ('Q1', 'Q2', 'Q3'):
        run.merge_in(t, 0, '(unknown)')
    for th in run.merging:
        th.join(240)
    check(not any(th.is_alive() for th in run.merging), 'every merge thread ended')
    return d


sys.exit(report([t_five_in_order, t_failing_middle_repaired, t_red_main_and_release, t_restart_and_flag,
                 t_run_drives_queue, t_run_repair_requeues, t_run_conflict_goes_to_fix,
                 t_run_rewritten_repair_taken, t_run_records_joined]))
