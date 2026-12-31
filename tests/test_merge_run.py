"""B1239: a merge-queue entry out for a repair with no repair session running does not hold a due restart."""
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import loop_upgrade as LU, merge_queue as MQ, merge_run as R  # noqa: E402


class Run:
    def __init__(self, merging):
        self.merging, self.held_merges, self.restart_due, self.restart_since = merging, [], False, None


def upgrade_tick(run) -> bool:
    """loop_upgrade.upgrade_tick with changed code waiting: True when it restarted."""
    went = []
    keep = {k: getattr(LU, k) for k in ('auto_upgrade', 'watch_code', 'restart_if_upgraded', 'on_person',
                                        'start_held', 'stopping')}
    LU.auto_upgrade = LU.watch_code = LU.start_held = lambda *a, **k: None
    LU.on_person = LU.stopping = lambda *a, **k: False
    LU.restart_if_upgraded = lambda: went.append(1)
    held = LU.CODE.get('held')
    LU.CODE['held'] = True
    try:
        LU.upgrade_tick(run)
    finally:
        for k, v in keep.items():
            setattr(LU, k, v)
        LU.CODE['held'] = held
    return bool(went)


def t_stale_repair_does_not_hold_restart():
    top = Path(tempfile.mkdtemp())
    q = R.QueueRun(top, 'main', lambda *a: 'true', size=1, root=top / 'gates', log=lambda s: None)
    q.queue = MQ.MergeQueue()
    q.queue.evicted.append('S1')  # 'Being repaired' in the queue, but no repair session runs for it
    stop = threading.Event()
    t = threading.Thread(target=stop.wait, args=(60,), name='merge:S1', daemon=True)  # its landing() waits
    t.start()
    R._RUNS[('b1239-test', 'main')] = q
    try:
        eq(R.stale_repairs(), {'S1'}, 'the entry with no repair session is stale')
        eq(R.restart_holders([t]), [], 'its merge thread does not hold the restart')
        check(upgrade_tick(Run([t])), 'the run restarts on the changed code (the restarted run merges S1 again)')
        q.in_session = 'S1'  # a repair session runs for it now (B1312: `in_session`, not the thread's `repairing`)
        eq(R.restart_holders([t]), [t], 'a merge whose repair session runs holds the restart')
        check(not upgrade_tick(Run([t])), 'the run waits for that repair')
    finally:
        stop.set()
        R._RUNS.pop(('b1239-test', 'main'), None)


def t_repair_not_started_does_not_hold_restart():
    """B1312: an evicted entry whose repair thread holds the repair worktree but has started no session yet (it
    waits on a fetch, a check of main, the usage limits) is stale too; once a session runs, it holds the restart."""
    top = Path(tempfile.mkdtemp())
    q = R.QueueRun(top, 'main', lambda *a: 'true', size=1, root=top / 'gates', log=lambda s: None)
    q.queue = MQ.MergeQueue()
    q.queue.evicted.append('S2')
    go, inside, session = threading.Event(), threading.Event(), threading.Event()

    def repair_in(q_, tid, branch):  # stands in for the steps before a session: it never gets that far
        inside.set()
        go.wait(60)
        return ''
    keep = R._repair_in
    R._repair_in = repair_in
    merge = threading.Thread(target=go.wait, args=(60,), name='merge:S2', daemon=True)
    merge.start()
    R._RUNS[('b1312-test', 'main')] = q
    rep = threading.Thread(target=R._queue_repair, args=(q, 'S2', 'main'), daemon=True)
    try:
        rep.start()
        check(inside.wait(10), 'the repair thread holds the repair worktree')
        eq(R.stale_repairs(), {'S2'}, 'no repair session started: stale')
        eq(R.restart_holders([merge]), [], 'its merge thread does not hold the restart')
        s = threading.Thread(target=R.in_session, args=(q, 'S2', lambda: session.wait(60)), daemon=True)
        s.start()
        for _ in range(100):
            if R.restart_holders([merge]):
                break
            threading.Event().wait(0.05)
        eq(R.restart_holders([merge]), [merge], 'a running repair session holds the restart')
        session.set()
        s.join(10)
        eq(R.restart_holders([merge]), [], 'the session ended: stale again')
    finally:
        go.set()
        session.set()
        R._repair_in = keep
        R._RUNS.pop(('b1312-test', 'main'), None)


def t_run_gate_cmd_narrows_cargo_only():
    """B1295: the run's gate narrows only the bare `cargo test`; fmt and clippy stay; never a Python suite alone."""
    from agent_runner import state
    import types
    keep = state.C
    C = state.C = types.SimpleNamespace(run={'test': 'cargo fmt --check && cargo clippy && cargo test'})
    try:
        d = Path(tempfile.mkdtemp())
        eq(R.run_gate_cmd('X', d, ['cargo:app:a'], False),
           'cargo fmt --check && cargo clippy && cargo test -p app --test a', 'only cargo test narrowed')
        eq(R.run_gate_cmd('X', d, ['cargo:app:a'], True), C.run['test'], 'a whole gate is `test`')
        eq(R.run_gate_cmd('X', d, ['test_x.py'], False), C.run['test'], 'a suite not in this tree: `test` whole')
    finally:
        state.C = keep


def _git(d, *a):
    import subprocess
    r = subprocess.run(['git', *a], cwd=str(d), capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stdout, r.stderr)


def t_red_main_fix_jumps_the_stack():
    """B1326: main fails the gate; 5 merges queued ahead of its fix all fail on it. Once a gate fails, the queued
    critical fix is tested alone on main and lands first, and the rest land after it instead of being evicted."""
    top = Path(tempfile.mkdtemp())
    d = top / 'repo'
    d.mkdir()
    for a in (('init', '-q', '-b', 'main'), ('config', 'user.email', 't@t'), ('config', 'user.name', 't')):
        _git(d, *a)
    (d / 'red').write_text('main fails\n')
    _git(d, 'add', '-A')
    _git(d, 'commit', '-q', '-m', 'start')
    ids = ['T1', 'T2', 'T3', 'T4', 'T5']
    for t in ids + ['FIX']:
        _git(d, 'checkout', '-q', '-b', f'task/{t}', 'main')
        if t == 'FIX':
            _git(d, 'rm', '-q', 'red')
        else:
            (d / f'{t}.txt').write_text('ok\n')
            _git(d, 'add', '-A')
        _git(d, 'commit', '-q', '-m', f'{t} work')
        _git(d, 'checkout', '-q', 'main')
    bases = {}
    q = R.QueueRun(d, 'main', lambda tid, g, s, f: 'sleep 0.2; test ! -e red', size=5, root=top / 'gates',
                   urgent=lambda t: t == 'FIX', repair=lambda t, w: False, can_start=lambda: True, log=lambda s: None)
    for t in ids:
        q.add(t)
    q.tick()  # their gates start: the fix comes in behind a running stack
    q.add('FIX')
    eq(q.queue.order()[-1], 'FIX', 'the fix queues behind the stack under test')
    real = q._prepare

    def prep(tid, g):
        bases.setdefault(tid, []).append(q.stacks[tid])
        real(tid, g)
    q.pool.prepare = prep
    check(q.run_until_empty(120), 'the queue empties')
    eq(bases['FIX'][0], (), 'the fix is gated alone on main')
    eq(q.landed[0], 'FIX', 'the fix lands first')
    check(len(q.landed) >= 4, f'the merges behind it land too, not evicted for main\'s failure ({q.landed})')


def t_move_top_gates_alone_first():
    """F888: `plan move ID top` on a queued entry: it moves ahead of the stack and is gated alone on main first."""
    from agent_runner import plan, state
    top = Path(tempfile.mkdtemp())
    d = top / 'repo'
    d.mkdir()
    for a in (('init', '-q', '-b', 'main'), ('config', 'user.email', 't@t'), ('config', 'user.name', 't')):
        _git(d, *a)
    (d / 'a').write_text('a\n')
    _git(d, 'add', '-A')
    _git(d, 'commit', '-q', '-m', 'start')
    for t in ('T1', 'T2', 'T3'):
        _git(d, 'checkout', '-q', '-b', f'task/{t}', 'main')
        (d / f'{t}.txt').write_text('ok\n')
        _git(d, 'add', '-A')
        _git(d, 'commit', '-q', '-m', f'{t} work')
        _git(d, 'checkout', '-q', 'main')
    (d / 'TODO.md').write_text('# Tasks\n\n- [ ] **T1** one\n- [ ] **T2** two\n- [ ] **T3** three\n')
    q = R.QueueRun(d, 'main', lambda tid, g, s, f: 'sleep 0.2', size=3, root=top / 'gates',
                   repair=lambda t, w: False, can_start=lambda: True, log=lambda s: None)
    for t in ('T1', 'T2', 'T3'):
        q.add(t)
    q.tick()
    bases = {}
    real = q._prepare

    def prep(tid, g):
        bases.setdefault(tid, []).append(q.stacks[tid])
        real(tid, g)
    q.pool.prepare = prep
    keep = state.ROOT
    state.ROOT = d
    R._RUNS[(str(d), 'main')] = q
    try:
        plan.move('T3', 'top', todo=d / 'TODO.md')
        eq(q.queue.order()[0], 'T3', 'the moved entry is first in the queue')
        check(q.run_until_empty(120), 'the queue empties')
        eq(bases['T3'][-1], (), 'it is gated alone on main')
        eq(q.landed[0], 'T3', 'it lands first')
        R._RUNS.pop((str(d), 'main'), None)  # the CLI's own process: no queue there, a mark for the run
        for t in ('T1', 'T2'):
            q.add(t)
        plan.move('T2', 'top', todo=d / 'TODO.md')
        check((d / '.runner' / 'move-top' / 'T2').is_file(), 'a CLI move leaves a mark for the run')
        eq(R.take_moves(q), ['T2'], 'the run takes the mark: T2 is gated alone next')
        eq(q.queue.order()[0], 'T2', 'T2 is first')
        check(not (d / '.runner' / 'move-top' / 'T2').exists(), 'the mark is used up')
    finally:
        state.ROOT = keep
        R._RUNS.pop((str(d), 'main'), None)



def t_gate_stops_at_first_failing_suite():
    """F889: a gate of 5 suites where suite 2 fails runs no suite after it and names suite 2."""
    import re
    import subprocess
    from agent_runner import state, flake_marker as FM
    import types
    keep = state.C
    state.C = types.SimpleNamespace(run={'test': 'false'})
    try:
        d = Path(tempfile.mkdtemp())
        (d / 'tests').mkdir()
        names = [f'test_s{i}.py' for i in range(1, 6)]
        for i, n in enumerate(names, 1):
            (d / 'tests' / n).write_text(f"open('ran{i}', 'w').close()\nraise SystemExit({1 if i == 2 else 0})\n")
        cmd = R.run_gate_cmd('X', d, names, False)
        r = subprocess.run(['sh', '-c', cmd], cwd=d, capture_output=True, text=True)
        check(r.returncode != 0, 'the gate fails')
        eq(sorted(p.name for p in d.glob('ran*')), ['ran1', 'ran2'], 'no suite after the failing one runs')
        eq(re.findall(FM.GATE_FAILURES, r.stdout, re.M), ['tests/test_s2.py'], 'suite 2 is reported')
    finally:
        state.C = keep

def t_gate_reruns_failed_suite_then_whole_gate():
    """F904: a suite that fails once and passes alone is a flake; the gate then runs once more so the suites after
    the stop run too, and the entry passes. A gate killed whole (low memory) runs once more before it fails."""
    import shlex
    from agent_runner import gate_pool as GP, flake_marker as FM
    d = Path(tempfile.mkdtemp())
    (d / 'tests').mkdir()
    for i in (1, 2, 3):
        body = f"open({str(d / 'log')!r}, 'a').write('s{i} ')\n"
        if i == 2:
            body += (f"import os\nm = {str(d / 'once')!r}\n"
                     "if not os.path.exists(m):\n    open(m, 'w').close()\n    raise SystemExit(1)\n")
        (d / 'tests' / f'test_s{i}.py').write_text(body)
    cmd = '; '.join(f'echo "== tests/test_s{i}.py"; python3 tests/test_s{i}.py || '
                    f'{{ echo "FAILED or timed out: tests/test_s{i}.py"; exit 1; }}' for i in (1, 2, 3))
    flaked = []
    pool = GP.GatePool(d / 'gates', lambda e, g: cmd.replace('tests/', shlex.quote(str(d)) + '/tests/'), size=1,
                       failures=FM.GATE_FAILURES.replace('tests/', '\\S*tests/'),
                       retest=FM.retest_cmd, file_flake=lambda n, e: flaked.append(n), can_start=lambda: True,
                       timeout=60)
    pool.start('X')
    r = pool.result('X', 60)
    eq(r.status, 'pass', 'the flaky suite does not fail the entry')
    eq((d / 'log').read_text().split(), ['s1', 's2', 's2', 's1', 's2', 's3'], 'rerun alone, then the gate once more')
    check(flaked and flaked[0].endswith('tests/test_s2.py'), 'the flake is filed')
    k = d / 'killed'
    kill = f'if [ -e {k} ]; then true; else touch {k}; kill -9 $$; fi'
    pool2 = GP.GatePool(d / 'gates2', lambda e, g: kill, size=1, failures=FM.GATE_FAILURES, retest=FM.retest_cmd,
                        can_start=lambda: True, timeout=60)
    pool2.start('Y')
    eq(pool2.result('Y', 60).status, 'pass', 'a gate killed whole runs once more before it fails')


def t_gate_real_oom_kill_runs_once_more():
    """T322: a real kernel low-memory kill (a cgroup capped at 50 MB, via systemd-run) of the gate's last
    command runs the gate once more before it fails. Skipped where a user systemd scope cannot be made."""
    import shutil
    import subprocess
    from agent_runner import gate_pool as GP, flake_marker as FM
    if not shutil.which('systemd-run'):
        print('skip: no systemd-run')
        return
    probe = subprocess.run(['systemd-run', '--user', '--scope', '-q', 'true'], capture_output=True, timeout=30)
    if probe.returncode != 0:
        print('skip: no user systemd scope')
        return
    d = Path(tempfile.mkdtemp())
    k = d / 'oomed'
    hog = ('systemd-run --user --scope -q -p MemoryMax=50M -p MemorySwapMax=0 '
           'python3 -c "x = bytearray(300 * 1024 * 1024)"')
    cmd = f'if [ -e {k} ]; then true; else touch {k}; {hog}; fi'
    pool = GP.GatePool(d / 'gates', lambda e, g: cmd, size=1, failures=FM.GATE_FAILURES, retest=FM.retest_cmd,
                       can_start=lambda: True, timeout=60)
    pool.start('Z')
    r = pool.result('Z', 90)
    check(k.exists(), 'the first gate ran the memory hog')
    eq(r.status, 'pass', 'a gate the kernel killed for low memory runs once more and passes')
    check('gate killed (SIGKILL)' in r.output, 'the output says the gate was killed and run once more')


def t_live_queue_failing_stack_stops_at_first_suite():
    """T315: F889 live: a real merge queue (git repo, gate worktrees, the gate's shell loop) with a stack of two
    entries, the second breaking suite 2 of 5: the first lands, the second's gate runs no suite after suite 2,
    and its why names suite 2."""
    import subprocess
    import types
    from agent_runner import state
    gate = ('for t in tests/test_*.py; do echo "== $t"; timeout 900 python3 "$t" || '
            '{ echo "FAILED or timed out: $t"; exit 1; }; done')
    keep = state.C
    state.C = types.SimpleNamespace(run={'test': gate})
    top = Path(tempfile.mkdtemp())
    repo, log = top / 'repo', top / 'suites.log'

    def git(*a):
        r = subprocess.run(['git', '-C', str(repo), *a], capture_output=True, text=True)
        check(r.returncode == 0, f'git {a[0]}: {r.stderr.strip()}')

    def suite(i, fail=False):
        return (f"open({str(log)!r}, 'a').write('s{i} {'fail' if fail else 'ok'}\\n')\n"
                f"raise SystemExit({1 if fail else 0})\n")
    try:
        (repo / 'tests').mkdir(parents=True)
        git('init', '-q', '-b', 'main')
        git('config', 'user.email', 't@t')
        git('config', 'user.name', 't')
        for i in range(1, 6):
            (repo / 'tests' / f'test_s{i}.py').write_text(suite(i))
        git('add', '-A')
        git('commit', '-qm', 'base')
        for tid, fail in (('A1', False), ('B2', True)):
            git('checkout', '-qb', f'task/{tid}', 'main')
            (repo / f'{tid}.txt').write_text(tid)
            if fail:
                (repo / 'tests' / 'test_s2.py').write_text(suite(2, True))
            git('add', '-A')
            git('commit', '-qm', tid)
        git('checkout', '-q', 'main')
        q = R.QueueRun(repo, 'main', lambda t, d, s, f: R.run_gate_cmd(t, d, s, True), size=1, root=top / 'gates',
                       log=lambda s: None, settings=lambda: {}, limits=lambda: False)
        q.add('A1')
        q.add('B2')
        check(q.run_until_empty(timeout=120), 'the queue empties')
        eq(q.landed, ['A1'], 'the passing entry lands')
        check('test_s2' in (q.results.get('B2') or ''), f'the failing entry is out, its why names suite 2: {q.results}')
        lines = log.read_text().split()
        lines = [' '.join(lines[i:i + 2]) for i in range(0, len(lines), 2)]
        first = lines.index('s2 fail')
        eq([x for x in lines[first:] if not x.startswith('s2')], [], 'no suite after the failing one runs')
    finally:
        state.C = keep


sys.exit(report([t_live_queue_failing_stack_stops_at_first_suite, t_gate_real_oom_kill_runs_once_more, t_gate_reruns_failed_suite_then_whole_gate, t_gate_stops_at_first_failing_suite, t_move_top_gates_alone_first, t_red_main_fix_jumps_the_stack, t_run_gate_cmd_narrows_cargo_only, t_stale_repair_does_not_hold_restart,
                    t_repair_not_started_does_not_hold_restart]))
