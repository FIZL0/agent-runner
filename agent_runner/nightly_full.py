"""F907: the nightly full test, for rapid mode (merge_test = false, F906).

Merges run no gate then, so once a night `nightly(...)` runs the full [run] test on main. A green run
records main's commit as the last green one; a red run bisects the merges on main since the last green
commit (first-parent history), finds the first one whose tree fails, and files one critical B task
naming it. Its state lives in .runner/nightly_full.json: {"day", "green"}.

The test command runner and the task filer are passed in, so tests and callers choose them;
by default the test runs in a detached worktree and the task is filed with plan.add."""
import json
import os
import subprocess
import tempfile
import time

STATE = os.path.join('.runner', 'nightly_full.json')


def _git(root, *args):
    return subprocess.run(['git', '-C', root, *args], capture_output=True, text=True, check=True).stdout.strip()


def load_state(root):
    try:
        with open(os.path.join(root, STATE)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(root, state):
    p = os.path.join(root, STATE)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as f:
        json.dump(state, f)


def due(state, day):
    """True when tonight's run has not happened yet (one run per day)."""
    return state.get('day') != day


def merges_since(root, good, head):
    """The commits on main's first-parent line after `good` up to `head`, oldest first."""
    rng = f'{good}..{head}' if good else head
    out = _git(root, 'rev-list', '--first-parent', '--reverse', rng)
    return out.split() if out else []


def bisect(commits, passes):
    """The first commit of `commits` (oldest first, the last known to fail) where `passes` is false;
    the commit before the list passed."""
    lo, hi = 0, len(commits) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if passes(commits[mid]):
            lo = mid + 1
        else:
            hi = mid
    return commits[hi]


def worktree_runner(root, test_cmd, timeout=3600):
    """passes(sha): run `test_cmd` in a detached worktree of `sha`; True when it exits 0."""
    def passes(sha):
        d = tempfile.mkdtemp(prefix='nightly-full-')
        wt = os.path.join(d, 'wt')
        _git(root, 'worktree', 'add', '--detach', wt, sha)
        try:
            r = subprocess.run(test_cmd, shell=True, cwd=wt, capture_output=True, timeout=timeout)
            return r.returncode == 0
        except subprocess.TimeoutExpired:
            return False
        finally:
            subprocess.run(['git', '-C', root, 'worktree', 'remove', '--force', wt], capture_output=True)
            try:
                os.rmdir(d)
            except OSError:
                pass
    return passes


def plan_filer(text):
    from agent_runner import plan
    return plan.add('B', text, pri='critical')


def bug_text(root, sha, test_cmd):
    subject = _git(root, 'log', '-1', '--format=%s', sha)
    return (f'The nightly full test fails on main since merge {sha[:12]} ("{subject}"), found by bisecting '
            f'the merges since the last green run (F907); rapid mode merges run no tests, so later merges '
            f'build on it. Check: `{test_cmd}` passes on main.')


def nightly(root, test_cmd, passes=None, file_task=plan_filer, day=None, branch='main'):
    """Run tonight's full test once. Returns None (not due or no test), 'green', or the filed task's id."""
    day = day or time.strftime('%Y-%m-%d')
    state = load_state(root)
    if not test_cmd or not due(state, day):
        return None
    passes = passes or worktree_runner(root, test_cmd)
    head = _git(root, 'rev-parse', branch)
    state['day'] = day
    if passes(head):
        state['green'] = head
        save_state(root, state)
        return 'green'
    good = state.get('green')
    commits = merges_since(root, good, head) or [head]
    bad = bisect(commits, passes) if good else head
    save_state(root, state)
    return file_task(bug_text(root, bad, test_cmd))
