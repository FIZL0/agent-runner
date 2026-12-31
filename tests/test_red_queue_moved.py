"""B1335: an entry whose gate failed on a red tip of the shared branch, checked only after the fix landed there,
goes back in the merge queue (its gate runs again on the new tip), not parked (agent_runner/red_queue.py)."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402


def git(d, *a):
    r = subprocess.run(['git', *a], cwd=str(d), capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r.stdout


def project(name: str) -> Path:
    """A repo whose main fails `check.py` (daily_doubles_picks) while RED is there."""
    top = Path(tempfile.mkdtemp())
    d = top / name
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    git(d, 'config', 'user.email', 't@t')
    git(d, 'config', 'user.name', 't')
    (d / 'plan').mkdir()
    (d / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **Q1** Q1 work\n', encoding='utf-8')
    (d / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (d / 'check.py').write_text('import os, sys\nif os.path.exists("RED"):\n'
                                '    print("FAILED: daily_doubles_picks")\n    sys.exit(1)\n')
    (d / 'RED').write_text('x\n')
    (d / 'runner.toml').write_text(
        f'[run]\ntest = "python3 check.py"\nmin_free_gb = 0\ntest_runs = 2\nremote = false\nrepair_merges = false\n'
        f'failures = \'^FAILED: (\\S+)\'\nretest = "python3 check.py"\n'
        f'merge_queue = true\nhome = "{(top / "home").as_posix()}"\n', encoding='utf-8')
    (d / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    return d


def t_fix_landed_before_check():
    from agent_runner import red_queue, runner as RR
    d = project('redmoved')
    RR.init(d)
    base = git(d, 'rev-parse', 'main').strip()  # the red tip the entry's gate ran on (and failed)
    git(d, 'rm', '-q', 'RED')  # the fix lands before the check runs
    git(d, 'commit', '-q', '-m', 'fix lands')
    w = d.parent / 'wt'
    git(d, 'worktree', 'add', '-q', '--detach', str(w), 'main')
    got = red_queue.check('Q1', 'main', w, 'FAILED: daily_doubles_picks\n', base=base)
    eq(got, red_queue.RETRY, 'the entry goes back in the queue: the branch moved since its gate')
    todo = git(d, 'show', 'main:plan/TODO.md')
    check('daily_doubles_picks' not in todo, 'no fix filed for a branch that passes', todo)
    red_queue.wait_fix('Q1', got, 'main', poll=0.01)  # returns at once: nothing to wait for
    check('Q1' not in red_queue.WAITING, 'not left waiting')
    # the same failure on an unmoved green tip is the task's own: no retry
    tip = git(d, 'rev-parse', 'main').strip()
    eq(red_queue.check('Q1', 'main', w, 'FAILED: daily_doubles_picks\n', base=tip), '', 'its own failure: repaired')


sys.exit(report([t_fix_landed_before_check]))
