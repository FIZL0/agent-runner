"""F862: `stop --all` stops every run up; the several-runs message names --all."""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import stop_where as SW  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


P = [{'name': 'a', 'root': '/x/a', 'run': {'up': True}},
     {'name': 'b', 'root': '/x/b', 'run': {'up': True}},
     {'name': 'c', 'root': '/x/c', 'run': {'up': False}}]

calls = []


def act(root, flags):
    calls.append((root, flags))
    return root != '/x/b' or '--force' not in flags, 'boom\nerr'


out = io.StringIO()
rc = SW.stop_all([], P, act, out)
check('stops each run up, not the one down', [c[0] for c in calls] == ['/x/a', '/x/b'])
check('says which', 'a: asked to stop (/x/a)' in out.getvalue() and 'b: asked to stop' in out.getvalue())
check('exit 0', rc == 0)

calls.clear()
out = io.StringIO()
rc = SW.stop_all(['--force'], P, act, out)
check('--force passed on', all(c[1] == ['--force'] for c in calls))
check('a failure is said, exit 1', rc == 1 and 'b: failed (/x/b): boom err' in out.getvalue() and 'a: stopped now' in out.getvalue())

out = io.StringIO()
SW.stop_all(['--undo'], P, lambda r, f: (True, ''), out)
check('--undo wording', 'stop taken back' in out.getvalue())

out = io.StringIO()
check('none up', SW.stop_all([], [P[2]], act, out) == 0 and 'no run is up' in out.getvalue())

_, why = SW.pick_run_up(P)
check('several-runs message mentions --all', 'stop --all' in why)

sys.exit(1 if fails else 0)
