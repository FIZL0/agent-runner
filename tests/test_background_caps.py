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

# F879: force ends by itself at the next weekly reset
on = 1_000_000.0
week = cap_hold.WEEK
iso = lambda t: __import__('datetime').datetime.fromtimestamp(t, __import__('datetime').timezone.utc).isoformat()
forced = [True]
cap_hold.FORCE_SINCE[0] = 0.0
check('force on: the tick notes when', not cap_hold.end_force_at_reset(forced, {'seven_day': {'resets_at': iso(on + 3 * 86400)}}, on)
      and cap_hold.FORCE_SINCE[0] == on and forced[0])
check('before the reset force stays on', not cap_hold.end_force_at_reset(forced, {'seven_day': {'resets_at': iso(on + 3 * 86400)}}, on + 86400)
      and forced[0] and cap_hold.FORCE_SINCE[0] == on)
check('after the weekly reset force ends', cap_hold.end_force_at_reset(forced, {'seven_day': {'resets_at': iso(on + 10 * 86400)}}, on + 4 * 86400)
      and not forced[0] and cap_hold.FORCE_SINCE[0] == 0)
check('no reading: a week on ends it', cap_hold.force_ended(on, None, on + week) and not cap_hold.force_ended(on, None, on + 3600))
cap_hold.FORCE_SINCE[0] = 0.0
check('a restart before the reset keeps force and its since',
      cap_hold.start_forced(False, {'forced': True, 'forced_since': on}) and cap_hold.FORCE_SINCE[0] == on)
forced = [True]
check('and the tick after it does not end force', not cap_hold.end_force_at_reset(forced, {'seven_day': {'resets_at': iso(on + 3 * 86400)}}, on + 7200) and forced[0])
check('a restart with force off clears since', not cap_hold.start_forced(False, {'forced': False, 'forced_since': on}) and cap_hold.FORCE_SINCE[0] == 0)
line = cap_hold.held_line({'usage': {'seven_day': 95}, 'forced': True, 'forced_since': on}, caps, on + 60)
check('the status line says since when force is on', 'on since ' in line and 'weekly reset' in line)
up = (Path(__file__).resolve().parent.parent / 'agent_runner' / 'watch_upgrade.py').read_text()
check('a restart carries forced_since', "'forced_since'" in up)
sys.exit(1 if fails else 0)
