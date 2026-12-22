"""F813: a failed gate's repair is retried until a session commits a fix, not given up after one."""
import subprocess as sp
import sys
import tempfile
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
    why = MR.repair('T3', 'main', d, glog, repair_merge=lambda *a: (calls.append(1), MR.RETRY[0] + str(len(calls)))[1], git=git, tries=3)
    check(len(calls) == 3 and MR.retryable(why), 'bounded: gives up after the tries')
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

sys.exit(1 if fails else 0)
