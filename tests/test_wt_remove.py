"""B977: remove_worktree retries a failed `git worktree remove`."""
import subprocess as sp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import wt_remove  # noqa: E402

calls, naps = [], []


def fake_git(*a, **kw):
    calls.append(a)
    return sp.CompletedProcess(a, 0 if len(calls) >= 3 else 1, '', '')


wt_remove.git = fake_git
r = wt_remove.remove_worktree('/x', '--force', nap=naps.append)
ok = r.returncode == 0 and len(calls) == 3 and len(naps) == 2 and calls[0] == ('worktree', 'remove', '--force', '/x')
calls.clear(); naps.clear()  # noqa: E702
wt_remove.git = lambda *a, **kw: (calls.append(a), sp.CompletedProcess(a, 1, '', ''))[1]
r = wt_remove.remove_worktree('/x', tries=2, nap=naps.append)
ok = ok and r.returncode == 1 and len(calls) == 2 and len(naps) == 1
print('ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
