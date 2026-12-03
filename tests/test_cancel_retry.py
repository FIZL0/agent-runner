import sys, types
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import cancel
calls = []
def git(*a):
    calls.append(a)
    return types.SimpleNamespace(returncode=0 if len(calls) >= 3 else 1, stderr='busy')
assert cancel.remove_worktree(git, 'x', pause=0).returncode == 0 and len(calls) == 3
calls.clear()
assert cancel.remove_worktree(lambda *a: calls.append(a) or types.SimpleNamespace(returncode=1), 'x', tries=2, pause=0).returncode == 1
assert len(calls) == 2
print('ok')
