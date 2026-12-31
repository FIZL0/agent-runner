"""F728: Home's restart policy per project (no / always / unless-stopped)."""
import json
import sys
import tempfile
import _tmproot  # noqa: F401  T300: its temp folders are removed at exit
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import home_boot as B  # noqa: E402
from agent_runner.state import EV_STOPPED  # noqa: E402

FAILS = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        FAILS.append(name)


tmp = Path(tempfile.mkdtemp())
ev = {}
for name, kinds in (('downed', ['run up', 'task started']), ('stopped', ['run up', EV_STOPPED]), ('never', [])):
    f = tmp / f'{name}.jsonl'
    f.write_text(''.join(json.dumps({'kind': k}) + '\n' for k in kinds))
    ev[name] = f
events = lambda root: ev[Path(root).name]  # noqa: E731
down = lambda root: {'up': False}  # noqa: E731
roots = ['/p/downed', '/p/stopped', '/p/never']

check('default policy is unless-stopped', B.policy_of({}, '/p/x') == 'unless-stopped')
check('empty registry: only the run the device took down starts',
      B.to_start({}, roots, down, events) == ['/p/downed'])
reg = B.set_policy({}, '/p/stopped', 'always')
B.set_policy(reg, '/p/downed', 'no')
check('always starts a stopped run, no keeps a downed one off', B.to_start(reg, roots, down, events) == ['/p/stopped'])
B.set_policy(reg, '/p/downed', 'unless-stopped')
check('the default is not kept in the registry', reg['restart'] == {'/p/stopped': 'always'})
check('a run up already is not started again', B.to_start(reg, roots, lambda r: {'up': True}, events) == [])
try:
    B.set_policy(reg, '/p/x', 'sometimes')
    check('an unknown policy is refused', False)
except ValueError:
    check('an unknown policy is refused', True)
said, acted = [], []
got = B.start_on_boot({}, roots, down, lambda r, n: acted.append((r, n)) or {'ok': True}, said.append, events)
check('start_on_boot starts with the start action and says so',
      got == ['/p/downed'] and acted == [('/p/downed', 'start')] and 'started' in said[0])

if FAILS:
    sys.exit(1)
