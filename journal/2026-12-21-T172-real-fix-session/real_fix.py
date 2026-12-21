"""T172: tests/test_merge_queue_run.py's conflict_repair, with the real fix session (M.refix) instead of a fake."""
import sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'tests'))
sys.path.insert(0, str(root))
import types  # noqa: E402
T = types.ModuleType('T')  # the suite without its run-everything tail
T.__file__ = str(root / 'tests/test_merge_queue_run.py')
src = (root / 'tests/test_merge_queue_run.py').read_text()
import os  # noqa: E402
keep = {k: os.environ.get(k) for k in ('CLAUDE_CONFIG_DIR', 'XDG_CONFIG_HOME')}  # _check hides the real login
exec(compile(src.split('\nsys.exit(report(')[0], 'test_merge_queue_run.py', 'exec'), T.__dict__)
for k, v in keep.items():
    if v is None:
        os.environ.pop(k, None)
    else:
        os.environ[k] = v
from agent_runner import merge as M  # noqa: E402

real = M.refix
d, calls, q = T.conflict_repair(
    'realfix', lambda wt: real('Q2', 'main', M.fixed('Q2'), ['shared.txt'], wt, msg='Q2: merge into main'))
print('calls', calls)
print('queue', q.done)
print('task/Q2 shared.txt:', repr(T.git(d, 'show', 'task/Q2:shared.txt')))
print('task/Q2 log:', T.git(d, 'log', '--oneline', '--graph', '-5', 'task/Q2'))
print('repo', d)
