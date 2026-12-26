"""T73: gate commands run with core dumps off; a crash still shows in the exit code."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _check  # noqa: E402,F401  (B1253: gate must not wait for the real machine's pressure)
from agent_runner.done import gate  # noqa: E402

fails = 0


def check(name, ok, got=''):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else f'  got {got!r}'))
    fails += not ok


if os.name == 'nt':
    print('skipped on Windows')
    sys.exit(0)
d = Path(__file__).resolve().parent.parent
rc, out = gate(d, cmd='sh -c "kill -SEGV \\$\\$"')
check('a crash still reports the signal', rc in (139, -11), rc)
rc, out = gate(d, cmd='ulimit -c')
check('the child sees a core limit of 0', rc == 0 and out.strip() == '0', out)
sys.exit(1 if fails else 0)
