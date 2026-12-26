"""B1256: a run started with --force says the caps are ignored, and `force --off` holds them again."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import cap_hold  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


caps = {'weekly_max': 90}
st = {'usage': {'seven_day': 95}, 'forced': True}
line = cap_hold.held_line(st, caps)
check('a forced run at 95% with weekly_max 90 shows the caps-ignored line', line.startswith('caps ignored'))
check('the line names force --off', '`force --off`' in line)
check('it does not say HELD', 'HELD' not in line)
check('forced under the caps: no line', cap_hold.held_line({'usage': {'seven_day': 50}, 'forced': True}, caps) == '')
check('force off at 95%: HELD', cap_hold.held_line({'usage': {'seven_day': 95}, 'forced': False}, caps).startswith('HELD'))

check('run --force starts forced', cap_hold.start_forced(True, None) is True)
check('no --force starts with the caps', cap_hold.start_forced(False, None) is False)
check('a restart after force --off keeps the caps', cap_hold.start_forced(True, {'forced': False}) is False)
check('a restart keeps force on', cap_hold.start_forced(False, {'forced': True}) is True)

src = (Path(__file__).resolve().parent.parent / 'agent_runner' / 'loop.py').read_text()
check('the loop no longer reads a.force for the caps', 'self.a.force or FORCED[0]' not in src and 'not a.force and' not in src)
sys.exit(1 if fails else 0)
