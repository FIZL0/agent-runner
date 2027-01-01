"""F813: a failed gate's repair is retried until a session commits a fix, not given up after one."""
import subprocess as sp
import sys
import tempfile
import _tmproot  # noqa: F401  T300: its temp folders are removed at exit
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import merge_retry as MR  # noqa: E402

fails = 0


def check(ok, what):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    fails += 0 if ok else 1


def git(*a, cwd=None):
    return sp.run(['git', *a], cwd=cwd, capture_output=True, text=True)


with tempfile.TemporaryDirectory() as t:
    d = Path(t)
    git('init', '-q', cwd=d)
    git('-c', 'user.email=a@b', '-c', 'user.name=a', 'commit', '-q', '--allow-empty', '-m', 'merge', cwd=d)
    start = git('rev-parse', 'HEAD', cwd=d).stdout.strip()
    glog = d / 'gate.log'
    glog.write_text('FAIL test_x', encoding='utf-8')
    calls = []

    def fake(tid, branch, cwd):  # 1: rewrites the merge, 2: commits nothing, 3: commits a fix on top
        calls.append(git('rev-parse', 'HEAD', cwd=cwd).stdout.strip())
        if len(calls) == 1:
            git('-c', 'user.email=a@b', '-c', 'user.name=a', 'commit', '-q', '--amend', '--allow-empty', '-m', 'x', cwd=cwd)
            return 'the repair session rewrote the merge instead of committing on top; see log'
        if len(calls) == 2:
            return 'the repair session committed nothing; its reason is in log'
        git('-c', 'user.email=a@b', '-c', 'user.name=a', 'commit', '-q', '--allow-empty', '-m', 'fix', cwd=cwd)
        return None

    why = MR.repair('T1', 'main', d, glog, repair_merge=fake, git=git)
    check(why is None, 'a third session that commits a fix ends the repair (not parked)')
    check(calls == [start] * 3, 'each retry starts on the merge as it was (a rewrite is redone on top)')
    check('The last repair session did not fix it' in glog.read_text() and 'FAIL test_x' in glog.read_text(),
          'the next session reads the gate output and why the last one failed')

    calls.clear()
    why = MR.repair('T2', 'main', d, glog, repair_merge=lambda *a: (calls.append(1), 'no agent can run')[1], git=git)
    check(why == 'no agent can run' and len(calls) == 1, 'a why no session can change is not retried')

    calls.clear()
    why = MR.repair('T3', 'main', d, glog, repair_merge=lambda *a: (calls.append(1), MR.RETRY[2 * (len(calls) % 2)] + str(len(calls)))[1], git=git, tries=3)
    check(len(calls) == 3 and MR.retryable(why), 'bounded: gives up after the tries')
    calls.clear()  # B1265: 'left edits uncommitted' twice, its details apart (a submodule's edits), stops at the 2nd
    why = MR.repair('T3', 'main', d, glog, repair_merge=lambda *a: (calls.append(1), MR.RETRY[2] + f'; see log{len(calls)} (extern/aurora)')[1], git=git)
    check(len(calls) == 2 and MR.retryable(why), 'B1265: the same kind of reason twice stops after the 2nd session')
    calls.clear()
    why = MR.repair('T3', 'main', d, glog, repair_merge=lambda *a: (calls.append(1), MR.RETRY[0])[1], git=git)
    check(len(calls) == 2 and MR.retryable(why), 'C109: the same reason twice stops after the 2nd session')

    # B1196: a session that amended its fix into the merge (B1141 parked so) keeps its fix, as a commit on top
    git('checkout', '-q', '-f', '--detach', start, cwd=d)
    calls.clear()

    def amend(tid, branch, cwd):
        calls.append(1)
        (cwd / 'fix.txt').write_text('fixed\n')
        git('add', 'fix.txt', cwd=cwd)
        git('-c', 'user.email=a@b', '-c', 'user.name=a', 'commit', '-q', '--amend', '-m', 'merge+fix', cwd=cwd)
        return 'the repair session rewrote the merge instead of committing on top; see log'
    why = MR.repair('T5', 'main', d, glog, repair_merge=amend, git=git)
    head = git('rev-parse', 'HEAD', cwd=d).stdout.strip()
    check(why is None and len(calls) == 1, 'a rewritten merge with a fix in it is taken, no new session')
    check(git('rev-parse', 'HEAD^', cwd=d).stdout.strip() == start, 'the fix is one commit on top of the merge')
    check(git('show', f'{head}:fix.txt', cwd=d).stdout == 'fixed\n', 'and holds the session\'s fix')

    # B1175: no repair session starts while the usage limits pause the run; it waits for the reset
    calls.clear()
    paused = [True, True, False]
    seen = []

    def during(*a):
        seen.append(paused[0])
        return MR.RETRY[0]

    def hold():
        while paused[0]:
            paused.pop(0)
    why = MR.repair('T4', 'main', d, glog, repair_merge=during, git=git, tries=2, hold=hold)
    check(seen == [False, False], 'a repair session starts only once the usage-limit pause has ended')

    # B1204: a session that commits nothing and ends in prose (no FLAKE:/MAIN: line) is one gate rerun, not 4 repairs
    calls.clear()
    nothing = lambda *a: (calls.append(1), MR.RETRY[0] + '; its reason is in log')[1]
    why = MR.repair('T5', 'main', d, glog, repair_merge=nothing, git=git, rerun=True)
    check(len(calls) == 1 and why.startswith(MR.RERUN_WHY), 'B1204: committed nothing, no marker: one gate rerun')
    from agent_runner import merge as M
    check(MR.RERUN_WHY == M.FLAKE, 'B1204: the rerun why is the one merge_run reads as a flake')
    calls.clear()
    why = MR.repair('T5', 'main', d, glog, repair_merge=nothing, git=git, rerun=True)
    check(len(calls) == 2 and MR.retryable(why), 'B1204: the rerun is once per task; the next failure gets repairs')

# B1227: a merge whose gate fails on a test file that passes alone lands (flake noted, no repair, place kept);
# one that fails again alone goes to the repair with the rerun's output
from agent_runner import merge_run as QR  # noqa: E402


def queue_case(tid, fail_times):
    top = Path(tempfile.mkdtemp())
    d = top / 'repo'
    d.mkdir()
    git('init', '-q', '-b', 'main', cwd=d)
    for k, v in (('user.email', 't@t'), ('user.name', 't')):
        git('config', k, v, cwd=d)
    (d / 'README').write_text('x\n')
    git('add', '-A', cwd=d)
    git('commit', '-q', '-m', 'start', cwd=d)
    git('checkout', '-q', '-b', f'task/{tid}', cwd=d)
    (d / 'tests').mkdir()
    cnt = top / 'runs'
    # fails its first `fail_times` runs, then passes
    (d / 'tests' / 'test_f.py').write_text(
        'import sys, pathlib\n'
        f'c = pathlib.Path({str(cnt)!r}); n = int(c.read_text()) if c.exists() else 0; c.write_text(str(n + 1))\n'
        f'sys.exit(1 if n < {fail_times} else 0)\n')
    git('add', '-A', cwd=d)
    git('commit', '-q', '-m', f'{tid} work', cwd=d)
    git('checkout', '-q', 'main', cwd=d)
    gate = lambda t, g, s, f: ('for t in tests/test_*.py; do echo "== $t"; python3 "$t" || '
                               '{ echo "FAILED or timed out: $t"; exit 1; }; done')
    repairs = []
    q = QR.QueueRun(d, 'main', gate, size=1, root=top / 'gates', can_start=lambda: True, log=lambda s: None,
                    repair=lambda t, why: (repairs.append(q.out.get(t, '')), False)[1])
    q.add(tid)
    q.run_until_empty(120)
    return q, repairs, d


q, repairs, d = queue_case('T7', 1)
check(q.landed == ['T7'], 'B1227: failed once, passed alone: the task lands')
check(repairs == [], 'B1227: and no repair session ran')
fl = (d / '.runner' / 'flakes.jsonl')
check(fl.exists() and '"test": "tests/test_f.py"' in fl.read_text() and '"task": "T7"' in fl.read_text(),
      'B1227: the flake is noted in .runner/flakes.jsonl with its test file and task')
q, repairs, d = queue_case('T8', 2)
check(q.landed == [] and len(repairs) == 1, 'B1227: failed again alone: the task goes to a repair')
check(bool(repairs) and 'rerun alone: tests/test_f.py' in repairs[0], 'B1227: the repair gets the rerun output')
from agent_runner import flake_marker as FM  # noqa: E402
import re  # noqa: E402
cut = '== tests/test_a.py\nok\n== tests/test_slow.py\nok   x\n\n(gate timed out)'
check(re.findall(FM.GATE_FAILURES, cut, re.M) == ['tests/test_slow.py'],
      'B1227: a gate cut off at its cap reruns the file it was in')

import threading  # noqa: E402
import time  # noqa: E402
from agent_runner import merge_retry as MRB  # noqa: E402
def bis_case(bad, n=8, slots=1, unbuildable=()):
    calls, peak, live, lk = [], [0], [0], threading.Lock()
    def f(g):
        with lk:
            calls.append(list(g)); live[0] += 1; peak[0] = max(peak[0], live[0])
        time.sleep(0.02)
        with lk:
            live[0] -= 1
        if len(g) > 1 and set(g) & set(unbuildable):
            return None
        return bool(set(g) & set(bad))
    got = MRB.bisect([f'T{i}' for i in range(n)], f, slots=lambda: slots)
    return got, calls, peak[0]
got, calls, _ = bis_case({'T2', 'T6'})
check(got == ['T2', 'T6'], f'F902: both culprits of a red batch are found in one search: {got}')
check(len(calls) <= 12, f'F902: at most 2 k log2 n gates for 2 culprits: {len(calls)}')
got, calls, peak = bis_case({'T5'}, slots=2)
check(got == ['T5'] and peak == 2, f'F902: with free gate slots the two halves run at once: {got} peak {peak}')
check(MRB.bisect(['A', 'B'], lambda g: len(g) == 2) == [], 'F902: halves both green is a clash: nobody blamed')
got, _, _ = bis_case({'T1'}, n=4, unbuildable={'T0'})
check(got == ['T1'], f'F902: a half that cannot be built is tried task by task: {got}')

with tempfile.TemporaryDirectory() as t:  # B1371: a merge held by the main checkout's edits gets no repair session
    d = Path(t)
    glog = d / 'gate.log'
    glog.write_text('uncommitted edits in the main checkout to files the merge changes: a.py', encoding='utf-8')
    calls, waited = [], []
    why = MR.repair('T9', 'main', d, glog, repair_merge=lambda *a: (calls.append(1), MR.RETRY[0])[1], git=git,
                    edits=lambda: waited.append(1))
    check(not calls, f'B1371: no repair session for a merge held by edits in the main checkout: {len(calls)}')
    check(why == MR.RERUN_WHY and waited, f'B1371: it waits for the edits, then the merge runs again: {why!r}')

sys.exit(1 if fails else 0)
