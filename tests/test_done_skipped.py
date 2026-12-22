"""F834b: a skipped check that cannot run unattended lands on the by-hand list, not Needs you."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import outcome
from agent_runner.done import unattended_by

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


sk = ['soak test: an hour-long wait on the T195 build', 'screenshot of the run page']
by = unattended_by(sk, ['runner', 'runner'])
check('hour-long wait goes to person', by == ['person', 'runner'])
o = outcome.from_flags('fixed', sk[:1], by[:1])
check('lands on by-hand list', o['by_hand'] == [sk[0]] and not o['checks'])
check('no Needs you card', not outcome.needs_person(o))
check('device kept', unattended_by(['wait 2 hours'], ['device']) == ['device'])
check('short check stays runner', unattended_by(['run the gate'], ['runner']) == ['runner'])
sys.exit(1 if fails else 0)
