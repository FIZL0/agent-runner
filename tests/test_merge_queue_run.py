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


def gate(top, peak=1):
    on = top / 'on'
    on.mkdir()
    # count the gates running at once; fail when the tree holds a bug or a red main. Each gate stays on until
    # `peak` were seen at once (or 30 s pass): the peak is reached by waiting on it, not by a sleep racing the load.
    return lambda tid, d, suites, full: (
        f'touch {on}/{tid}; ls {on} | wc -l >> {top}/peak; '
        f'for i in $(seq 300); do ls {on} | wc -l >> {top}/peak; grep -qx {peak} {top}/peak && break; sleep 0.1; done; '
        f'rm -f {on}/{tid}; '
        f'! grep -rqs bug --include=*.txt . && test ! -e red')


def landed_order(d):
    return [l.split(':')[0] for l in git(d, 'log', '--first-parent', '--format=%s', 'main').splitlines()
            if l.endswith('merged by the queue')][::-1]


def t_five_in_order():
    top, d = repo()
    ids = ['T1', 'T2', 'T3', 'T4', 'T5']
    for t in ids:
        task(d, t, {f'{t}.txt': 'ok\n'})
    q = R.QueueRun(d, 'main', gate(top, 3), size=3, root=top / 'gates', can_start=lambda: True, log=lambda s: None)
    for t in ids:
        q.add(t)
    check(q.run_until_empty(600), 'the queue empties')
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
    check(q.run_until_empty(600), 'the queue empties')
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
    check(q.run_until_empty(600), 'nothing waits on the red main or the release')
    eq(q.landed, ['B7', 'A1', 'V9'], 'all land: the fix, then the task, then the release')


def t_restart_and_flag():
    check(not R.restart_holds(None, False), 'no restart due: no hold')
    check(not R.restart_holds(0, True, now=10 ** 9), 'an empty queue: the restart goes, nothing held')
    check(not R.restart_holds(100, False, now=101), 'a fresh restart waits for the queue, holding nobody')
    check(R.restart_holds(100, False, now=100 + R.RESTART_WAIT), 'after restart_wait it stops new merges')
    check(R.on(), 'the merge queue is on by default')


def main_files(d):
    """What main's tree holds (not the checkout's index, which a landing may move after the ref)."""
    return git(d, 'ls-tree', '-r', '--name-only', 'main').split()


def t_run_drives_queue():
    """F767d1: a loop.Run hands finished tasks to the run's QueueRun (merge.merge -> merge_run.tries): they gate in
    the gate pool and land on main through land.land, recorded (ticked); a failing gate with no repair parks."""
    d = run_project(repair=False, ids=('P1', 'P2', 'P3'))
    said = (d / '.runner/run.log').read_text(encoding='utf-8')
    files = main_files(d)
    check('p1.txt' in files and 'p3.txt' in files, 'P1 and P3 landed on main through the queue', said[-1500:])
    check('BROKEN' not in files, 'P2, failing its gate, did not land')
    branches = git(d, 'branch', '--format=%(refname:short)').split()
    check('task/P1' not in branches and 'task/P3' not in branches, 'the landed tasks\' branches are gone (recorded)')
    check(any(b.startswith('wip/P2') for b in branches), 'P2 parked as wip/P2 (no repair: repair_merges off)')
    eq(git(d, 'status', '--porcelain').strip(), '', 'the main checkout is clean')
    check('crashed' not in said, 'no merge thread crashed', said[-600:])
    check('P2: not merged, parked as wip/P2 — its gate failed' in said, 'P2\'s park says its gate failed')


def t_run_repair_requeues():
    """F767d1: in the run, a failed gate goes to a repair session (merge.repair_merge, faked: it commits the fix);
    the repaired task/<ID> goes back in the queue and lands after the others."""
    from agent_runner import merge as M

    def fake_repair(tid, branch, cwd, riders=(), base=''):
        # T233: under load A1 can queue behind A2 and fail on A2's stack; its repair then has no BROKEN to remove
        git(cwd, 'rm', '-q', '--ignore-unmatch', 'BROKEN')
        git(cwd, 'commit', '-q', '--allow-empty', '-m', f'{tid}: repair')
        return None

    real, M.repair_merge = M.repair_merge, fake_repair
    real_held, M.agent_held = M.agent_held, lambda: ''
    try:
        d = run_project(repair=True, ids=('A1', 'A2', 'A3'))
    finally:
        M.repair_merge, M.agent_held = real, real_held
    said = (d / '.runner/run.log').read_text(encoding='utf-8')
    files = main_files(d)
    check('a1.txt' in files and 'a3.txt' in files and 'a2.txt' in files, 'all three landed, A2 after its repair',
          said[-1500:])
    check('BROKEN' not in files, 'what landed of A2 is its repair')
    check('A2: repaired; back in the queue, at the back' in said, 'the repaired one went back in the queue', said[-600:])
    landed = [l.split(': ')[0].split()[-1] for l in said.splitlines() if l.endswith('landed on main')]
    repaired = {t for t in ('A1', 'A2') if f'{t}: repaired; back in the queue' in said}  # T233: A1 too, under load
    check(bool(landed) and landed[-1] in repaired and 'A2' in landed and 'A3' in landed
          and landed.index('A3') < landed.index('A2'), 'and landed last',
          landed)


def t_repair_says_mains_own_holds():
    """B1170: a repair session that commits nothing and says the failure is main's own holds the entry for the
    critical fix (filed on main's plan), like a red main: not parked, no failed try."""
    from agent_runner import merge as M, red_queue

    calls = []

    def fake_repair(tid, branch, cwd, riders=(), base=''):
        calls.append(tid)
        # B1264: under load M1 or M3 can gate on a stack holding M2 and fail on its BROKEN; only M2's first repair
        # says the failure is main's own, every other repair removes BROKEN if it is there (as in T233)
        if tid == 'M2' and calls.count(tid) == 1:
            M.C.notes('fixer.log').write_text('=== repair\nit fails on main too.\nMAIN: check.py\n', encoding='utf-8')
            return f'the repair session committed nothing; its reason is in {M.C.notes("fixer.log")}'
        git(cwd, 'rm', '-q', '--ignore-unmatch', 'BROKEN')
        git(cwd, 'commit', '-q', '--allow-empty', '-m', f'{tid}: repair')
        return None

    held = []
    # T302: M1 and M3 land as part (their branches leave their plan lines open), and part_landed then edits and
    # commits TODO.md in the main checkout outside LANDING; filing M2's fix at that moment saw TODO.md mid-edit,
    # filed nothing and parked M2 (3 gate flakes). Here the part bookkeeping takes LANDING, as the fix filing
    # does, so the two take turns instead of racing; the product race itself is a follow-up of its own.
    from agent_runner import part_landed, state as S
    real_part = part_landed.after_part

    def after_part_landing(tid, branch):
        with S.LANDING:
            return real_part(tid, branch)
    part_landed.after_part = after_part_landing
    real, M.repair_merge = M.repair_merge, fake_repair
    real_held, M.agent_held = M.agent_held, lambda: ''
    real_wait, red_queue.wait_fix = red_queue.wait_fix, lambda tid, fix, branch, poll=None: held.append((tid, fix))
    try:
        d = run_project(repair=True, name='mainsown', ids=('M1', 'M2', 'M3'))
    finally:
        M.repair_merge, M.agent_held, red_queue.wait_fix = real, real_held, real_wait
        part_landed.after_part = real_part
    said = (d / '.runner/run.log').read_text(encoding='utf-8')
    check([t for t, _ in held] == ['M2'], 'M2 was held for a fix', (held, said[-1500:]))
    branches = git(d, 'branch', '--list').split()
    check(not any(b.startswith('wip/M2') for b in branches), 'M2 not parked')
    todo = git(d, 'show', 'main:plan/TODO.md')
    check(held and f'**{held[0][1]}**' in todo and '`check.py`' in todo, 'the critical fix is filed on main', todo)
    check('m2.txt' in main_files(d), 'M2 landed once back in the queue')


def run_project(repair: bool, name: str = '', ids: tuple = ('Q1', 'Q2', 'Q3')) -> Path:
    """T206: each test gives task ids of its own: the run keeps module-wide state by task id (landed, waiting,
    a queue's driver that outlives its test), so ids shared between tests raced each other under load."""
    from unittest import mock
    from agent_runner import loop, state as RR
    a, b, c = ids
    top = Path(tempfile.mkdtemp())
    d = top / (name or ('repaired' if repair else 'parked'))  # the test's run home is by repo name: one each
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    (d / 'plan').mkdir()
    (d / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n' + ''.join(
        f'- [ ] **{t}** {t} work\n' for t in ids), encoding='utf-8')
    (d / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (d / 'check.py').write_text('import os, sys\nsys.exit(1 if os.path.exists("BROKEN") else 0)\n')
    (d / 'runner.toml').write_text(
        f'[run]\ntest = "python3 check.py"\nmin_free_gb = 0\nremote = false\n'
        f'repair_merges = {"true" if repair else "false"}\n'
        f'merge_queue = true\nhome = "{(top / "home").as_posix()}"\n', encoding='utf-8')
    (d / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    task(d, a, {f'{a.lower()}.txt': 'ok\n'})
    task(d, b, {'BROKEN': 'x\n', f'{b.lower()}.txt': 'ok\n'})
    task(d, c, {f'{c.lower()}.txt': 'ok\n'})
    RR.init(d)
    run = loop.Run(mock.Mock(), 1, False, 'main', '', 30, 20, 5)
    for t in ids:
        run.merge_in(t, 0, '(unknown)')
    for th in run.merging:
        th.join(600)  # a deadline, not a pace: the threads end as soon as their tasks are through
    check(not any(th.is_alive() for th in run.merging), 'every merge thread ended')
    return d


class FakeQ:
    """F816: what `_repair_in` uses of a QueueRun."""
    def __init__(self):
        self.why, self.out, self.done = {}, {}, []
        self.limits = lambda: False

    def _remote(self):
        return ''

    def requeue(self, tid):
        self.done.append(('requeue', tid))

    def give_up(self, tid, why):
        self.done.append(('give_up', why))


def conflict_repair(name, refix):
    """F816: task/Q2 changes shared.txt, and so does main after it: `_repair_in`'s merge of Q2 conflicts.
    M.refix (the fix session) is faked."""
    from agent_runner import merge as M, state as RR
    top = Path(tempfile.mkdtemp())
    d = top / name
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    (d / 'runner.toml').write_text(f'[run]\ntest = "true"\nremote = false\nhome = "{(top / "home").as_posix()}"\n')
    (d / '.gitignore').write_text('.runner/\n')
    (d / 'shared.txt').write_text('start\n')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    task(d, 'Q2', {'shared.txt': 'task\n'})
    (d / 'shared.txt').write_text('main\n')
    git(d, 'commit', '-q', '-am', 'main moves')
    RR.init(d)
    calls, q = [], FakeQ()
    q.why['Q2'] = 'task/Q2 conflicts with the stack'

    def fake(tid, branch, ref, files, wt, undo=False, msg=''):
        calls.append((tid, files))
        return refix(wt)

    real, M.refix = M.refix, fake
    try:
        R._repair_in(q, 'Q2', 'main')
    finally:
        M.refix = real
    return d, calls, q


def t_conflict_goes_to_fix_session():
    """F816: a conflict in the repair goes to a fix session first; once it commits the merge, the entry requeues."""
    def refix(wt):
        (wt / 'shared.txt').write_text('main\ntask\n')
        git(wt, 'add', '-A')
        git(wt, 'commit', '-q', '--no-edit')
        return None
    d, calls, q = conflict_repair('conflictfix', refix)
    eq([(t, f) for t, f in calls], [('Q2', ['shared.txt'])], 'the fix session was given Q2\'s conflict')
    eq(q.done, [('requeue', 'Q2')], 'Q2 went back in the queue')
    eq(git(d, 'show', 'task/Q2:shared.txt'), 'main\ntask\n', 'task/Q2 holds the fixed merge')


def t_failed_fix_redoes_fresh():
    """F816: a fix session that does not fix the conflict reaches the fresh redo (conflict_redo), not a person."""
    from agent_runner import merge_fixable as MF
    d, calls, q = conflict_repair('conflictredo', lambda wt: 'it committed nothing')
    eq([t for t, _ in calls], ['Q2'], 'the fix session was tried first')
    check(len(q.done) == 1 and q.done[0][0] == 'give_up' and q.done[0][1].startswith(MF.FRESH)
          and 'its fix session did not fix it: it committed nothing' in q.done[0][1], 'then Q2 starts again fresh', q.done)


def t_stack_conflict_requeues():
    """B1196: a gate that could not run because the task conflicts with the stack (another queued task) gives
    the repair worktree a clean merge onto main: no repair session (it had nothing to fix and committed
    nothing, T116 and F797 parked so), the entry goes back in the queue on the stack as it is now."""
    from agent_runner import merge as M, state as RR
    top = Path(tempfile.mkdtemp())
    d = top / 'stackconflict'
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    (d / 'runner.toml').write_text(f'[run]\ntest = "true"\nremote = false\nhome = "{(top / "home").as_posix()}"\n')
    (d / '.gitignore').write_text('.runner/\n')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    task(d, 'Q3', {'own.txt': 'task\n'})
    RR.init(d)
    q, sessions = FakeQ(), []
    q.why['Q3'] = 'its gate failed'
    q.out['Q3'] = ('the gate could not run: task/Q3 conflicts with the stack (CONFLICT (content): Merge conflict '
                   'in CHANGELOG.md\nAutomatic merge failed; fix conflicts and then commit the result.)')
    real, M.repair_merge = M.repair_merge, lambda *a, **k: (sessions.append(a), 'the repair session committed nothing')[1]
    keep = M.C.run['repair_merges']
    M.C.run['repair_merges'] = True
    try:
        R._repair_in(q, 'Q3', 'main')
    finally:
        M.repair_merge = real
        M.C.run['repair_merges'] = keep
    eq(sessions, [], 'no repair session for a conflict with the stack that main does not have')
    eq(q.done, [('requeue', 'Q3')], 'Q3 went back in the queue')


def t_stack_conflict_again_holds():
    """B1261: the same commit conflicting with the stack a second time is not requeued (that looped ~100 times a
    minute): it waits out of the queue until the entries now in it have left, then goes back in."""
    from agent_runner import merge as M, state as RR
    top = Path(tempfile.mkdtemp())
    d = top / 'stackagain'
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    (d / 'runner.toml').write_text(f'[run]\ntest = "true"\nremote = false\nhome = "{(top / "home").as_posix()}"\n')
    (d / '.gitignore').write_text('.runner/\n')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    task(d, 'Q3', {'own.txt': 'task\n'})
    RR.init(d)
    q = R.QueueRun(d, 'main', lambda *a: 'true', size=1, root=top / 'gates', can_start=lambda: True, log=lambda s: None)
    q.queue.add('Q1')
    back = []
    q.requeue = back.append
    for _ in range(3):
        q.why['Q3'] = 'its gate failed'
        q.out['Q3'] = 'the gate could not run: task/Q3 conflicts with the stack (CONFLICT)'
        R._repair_in(q, 'Q3', 'main')
    eq(back, ['Q3'], 'requeued once, then held while the same commit clashes with the same stack')
    eq(q.stack_held, {'Q3': {'Q1'}}, 'Q3 waits for Q1 to leave the queue')
    q._free_stack_held()
    eq(back, ['Q3'], 'still held while Q1 is in the queue')
    q.queue.entries.clear()
    q._free_stack_held()
    eq((back, q.stack_held), (['Q3', 'Q3'], {}), 'back in the queue once Q1 left it')


def t_gates_run_through_limits():
    """B1185: a suspended slot (usage limits) does not stop the gates: a passing entry lands; a failing one
    waits for its repair session until the limits reset."""
    import threading
    import time
    from agent_runner import gate_pool as GP
    top, d = repo()
    task(d, 'L1', {'L1.txt': 'ok\n'})
    task(d, 'L2', {'L2.txt': 'bug\n'})
    held, waited = [True], []

    def repair(tid, why):
        def run():
            GP.wait_limits(q.limits, sleep=lambda s: (waited.append(tid), time.sleep(0.05)))
            wt = top / f'fix-{tid}'  # its own worktree: the queue keeps using the repo meanwhile
            git(d, 'worktree', 'add', '-q', str(wt), f'task/{tid}')
            (wt / f'{tid}.txt').write_text('fine\n')
            git(wt, 'commit', '-q', '-am', f'{tid} repair')
            q.requeue(tid)
        threading.Thread(target=run, daemon=True).start()
        return None

    q = R.QueueRun(d, 'main', gate(top), size=2, root=top / 'gates', repair=repair, can_start=lambda: True,
                   log=lambda s: None, limits=lambda: held[0])
    q.add('L1')
    q.add('L2')
    end = time.time() + 300
    while time.time() < end and not ('L1' in q.landed and waited):
        q.tick()
        time.sleep(0.05)
    eq(q.landed, ['L1'], 'a passing gate lands during the usage limits')
    check(waited and 'L2' not in q.landed, 'the failing one waits for its repair until the reset', waited)
    held[0] = False
    end = time.time() + 300
    while time.time() < end and 'L2' not in q.landed:  # the repair thread requeues it, then its gate runs
        q.tick()
        time.sleep(0.05)
    eq(q.landed, ['L1', 'L2'], 'the repaired one lands after the reset')


def t_test_runs_cap():
    """F852: test runs at once from the cores and load; a setting wins; a queue of 6 with a cap of 2 runs 2."""
    import time
    eq(R.test_runs_cap(32, 0.0, 0), 8, 'a quarter of 32 idle cores')
    eq(R.test_runs_cap(32, 24.0, 0), 2, 'a high load leaves room for fewer')
    eq(R.test_runs_cap(32, 40.0, 0), 1, 'an overloaded machine still runs one')
    eq(R.test_runs_cap(2, 0.0, 0), 1, 'at least one on a small machine')
    eq(R.test_runs_cap(32, 40.0, 5), 5, 'the setting sets it by hand')
    top, d = repo()
    ids = [f'C{i}' for i in range(6)]
    for t in ids:
        task(d, t, {f'{t}.py': 'ok\n'})
    q = R.QueueRun(d, 'main', gate(top, peak=2), size=6, root=top / 'gates', can_start=lambda: True,
                   log=lambda s: None, test_runs=lambda: 2)
    for t in ids:
        q.add(t)
    seen = False
    end = time.time() + 300
    while time.time() < end and len(q.landed) < 6:
        q.tick()
        seen = seen or any(e.get('wait') for e in q.state()['entries'])
        time.sleep(0.05)
    eq(sorted(q.landed), ids, 'all six land')
    eq(max(int(x) for x in (top / 'peak').read_text().split()), 2, 'never more than 2 test runs at once')
    check(seen, 'a held entry says it waits for a free test run')
    from agent_runner import ui_model_mqueue as U
    rows = U.merge_queue_rows({'merge_queue': {'entries': [{'id': 'X', 'state': 'testing', 'wait': True}]}})
    eq(rows['rows'][0]['words'], 'Waits for a free test run', 'the row says so')


def t_after_note_does_not_hold():
    """B1260: sunbird's B111 sat 'in the merge queue' for hours (through 3 restarts, the weekly cap's STOPPED
    beside it): its plan line's `after:` had a note in brackets behind the id, read as one long id that is never
    on main, so the queue held the entry for ever. Its dependency on main, the entry gates and lands."""
    from agent_runner import plan as P
    top, d = repo()
    git(d, 'commit', '-q', '--allow-empty', '-m', 'H1a: the dependency, on main')
    task(d, 'H1', {'H1.txt': 'ok\n'})
    line = ('- [ ] **H1** next try | files: a.rs | after: H1a (still broken after T57: first say why T57\'s check '
            '("held-k rate of 3 moves in 4 repeats in a long channel: Ctrl+K Return opened a 6-message channel '
            'in both runs and the check picks no other (filed T56)") missed it) — your answer: Yes')
    old = R.after_ids
    R.after_ids = lambda tid: tuple(P.fields(line).get('after', []))
    try:
        q = R.QueueRun(d, 'main', gate(top), size=1, root=top / 'gates', can_start=lambda: True, log=lambda s: None)
        q._on_main = lambda t: t in git(d, 'log', '--format=%s', 'main')
        q.queue.on_main = q._on_main
        q.add('H1')
        check(q.run_until_empty(120), 'the entry left the queue', q.state())
        eq(q.landed, ['H1'], 'it landed')
    finally:
        R.after_ids = old


def t_after_with_no_commits_does_not_hold():
    """B1263: agent-lab T39 (after: T27) and agent-runner T169 (after: B1135) were queued, later tasks queued and
    landed past them, and they never merged or logged again: their dependency was ticked with no commits of its
    own on main and no task branch left, so nothing could ever bring it and the queue held the entry for ever.
    A dependency with no branch and no place in the queue is not waited on: the entry lands, and the log says why."""
    top, d = repo()
    task(d, 'H2', {'H2.txt': 'ok\n'})
    task(d, 'H3', {'H3.txt': 'ok\n'})
    old = R.after_ids
    R.after_ids = lambda tid: ('H2a',) if tid == 'H2' else ()
    said = []
    try:
        q = R.QueueRun(d, 'main', gate(top), size=1, root=top / 'gates', can_start=lambda: True, log=said.append)
        q.add('H2')
        q.add('H3')
        check(q.run_until_empty(120), 'the queue emptied', q.state())
        eq(sorted(q.landed), ['H2', 'H3'], 'both landed, the one queued first too')
        check(any('H2a' in s and 'no task branch' in s for s in said), 'the log says why it did not wait', said)
    finally:
        R.after_ids = old


def t_held_head_gated_before_later():
    """B1343: agent-lab T39 (after: T27, ticked with no commits and no branch) sat at #1 'Waiting for a gate'
    while F50 and F51 behind it were gated and landed. The entry at the head is gated on the first tick, beside
    the later ones, and lands first; it never stays pending while one behind it tests."""
    top, d = repo()
    for t in ('H4', 'H5', 'H6'):
        task(d, t, {f'{t}.txt': 'ok\n'})
    old = R.after_ids
    R.after_ids = lambda tid: ('H4a',) if tid == 'H4' else ()
    try:
        q = R.QueueRun(d, 'main', gate(top), size=3, root=top / 'gates', can_start=lambda: True, log=lambda s: None)
        for t in ('H4', 'H5', 'H6'):
            q.add(t)
        q.tick()
        st = {e['id']: e['state'] for e in q.state()['entries']}
        eq(st.get('H4'), 'testing', f'the head entry is gated on the first tick {st}')
        check(q.run_until_empty(120), 'the queue emptied', q.state())
        eq(q.landed, ['H4', 'H5', 'H6'], 'they land in queue order, the head first')
    finally:
        R.after_ids = old


def put(d, files):
    for f, s in files.items():
        (d / f).parent.mkdir(parents=True, exist_ok=True)
        (d / f).write_text(s)


def cargo_task(d, tid, files):
    git(d, 'branch', f'task/{tid}', 'main')
    git(d, 'checkout', '-q', f'task/{tid}')
    put(d, files)
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', f'{tid} work')
    git(d, 'checkout', '-q', 'main')


def cargo_repo():
    top, d = repo()
    put(d, {'Cargo.toml': '[package]\nname = "demo"\nversion = "0.1.0"\n', 'src/lib.rs': 'pub fn a() {}\n',
            'tests/a.rs': '#[test] fn a() {}\n'})
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'cargo')
    return top, d


def t_selection_and_test_since():
    """B1295: the queue honours [run] test_since on the shared branch's tip, keeps its whole-gate cadence, and in a
    Cargo project narrows only `cargo test` for an integration-test-only change; sources, unknown paths and no
    settings run the whole gate."""
    seen = []

    def gate_cmd(tid, d, suites, full):
        seen.append((tid, list(suites), full))
        return 'true'

    def run(d, top, ids, settings):
        said = []
        q = R.QueueRun(d, 'main', gate_cmd, size=1, root=top / 'gates', can_start=lambda: True, log=said.append,
                       settings=lambda: settings)
        for t in ids:
            q.add(t)
            check(q.run_until_empty(120), f'{t} landed', q.state())
        return said

    top, d = cargo_repo()
    cargo_task(d, 'C1', {'tests/a.rs': '#[test] fn a2() {}\n'})
    cargo_task(d, 'C2', {'src/lib.rs': 'pub fn b() {}\n'})
    cargo_task(d, 'C3', {'odd/thing.bin': 'x\n'})
    cargo_task(d, 'C4', {'docs/x.md': 'x\n'})
    seen.clear()
    run(d, top, ['C1', 'C2', 'C3', 'C4'], {'full_gate_every': 10})
    eq(seen[0], ('C1', ['cargo:demo:a'], False), 'a Rust integration test change picks that test alone')
    eq(seen[1][2], True, 'a Rust source change is the whole gate')
    eq(seen[2][2], True, 'an unknown path is the whole gate')
    eq(seen[3], ('C4', [], False), 'docs pick no suite (the run gate then runs `test` whole)')

    top, d = cargo_repo()
    for t in ('N1', 'N2'):
        cargo_task(d, t, {f'tests/{t.lower()}.rs': '#[test] fn n() {}\n'})
    seen.clear()
    run(d, top, ['N1', 'N2'], {})
    eq([s[2] for s in seen], [False, False], 'no settings: the default cadence, not every merge whole')

    top, d = cargo_repo()
    ids = [f'S{i}' for i in range(5)]
    for t in ids:
        cargo_task(d, t, {f'{t}.txt': 'ok\n'})
    seen.clear()
    mark = top / 'since'
    said = run(d, top, ids, {'test_since': f'echo {{base}} >> {mark}', 'full_gate_every': 3, 'full_every_hours': 0})
    ran = mark.read_text().split() if mark.exists() else []
    eq([s[0] for s in seen], ['S2'], 'the 3rd merge runs the whole gate; the others run test_since')
    check(len(ran) == 4, 'test_since ran for the other four', (ran, said))
    tips = git(d, 'log', '--first-parent', '--format=%H', 'main').split()
    check(all(b in tips for b in ran), 'test_since ran on a tip of main, which only moves on a passed gate', ran)
    check(any('[run] test_since' in s for s in said), 'the log says the gate used test_since', said)

    top, d = cargo_repo()
    for t in ('H1', 'H2'):
        cargo_task(d, t, {f'{t}.txt': 'ok\n'})
    seen.clear()
    run(d, top, ['H1', 'H2'], {'test_since': 'true {base}', 'full_gate_every': 10, 'full_every_hours': 24})
    eq([s[0] for s in seen], ['H1'], 'full_every_hours: the first merge of a run is whole, then test_since')

    # another Python project (tests/test_*.py, no agent_runner/) and a JS one: no AgentRunner assumption
    for files in ({'tests/test_x.py': 'x\n'}, {'package.json': '{}\n', 'src/a.js': 'x\n'}):
        top, d = repo()
        cargo_task(d, 'P1', files)
        seen.clear()
        run(d, top, ['P1'], {'full_gate_every': 10})
        check(seen[0][2], f'{list(files)}: the whole gate, no suite of its own run', seen)


sys.exit(report([t_held_head_gated_before_later, t_selection_and_test_since, t_after_with_no_commits_does_not_hold, t_after_note_does_not_hold, t_five_in_order, t_failing_middle_repaired, t_red_main_and_release, t_restart_and_flag,
                 t_run_drives_queue, t_run_repair_requeues, t_repair_says_mains_own_holds,
                 t_conflict_goes_to_fix_session, t_failed_fix_redoes_fresh, t_stack_conflict_requeues, t_stack_conflict_again_holds, t_gates_run_through_limits, t_test_runs_cap]))
