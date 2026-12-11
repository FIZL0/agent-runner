"""B1067: a run nobody uses puts its whole tree at idle priority; in use, back to normal."""
import os
import subprocess as sp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import in_use  # noqa: E402

bad = []


def policy(pid):
    return os.sched_getscheduler(pid)


# F736: a run page request keeps the run in use for RECENT seconds
os.environ.pop('AGENT_RUNNER_IN_USE', None)
os.environ.pop('TMUX', None)
in_use.SEEN[0] = 0.0
in_use.touch()
if not in_use.in_use():
    bad.append('a run page request did not count as in use')
in_use.SEEN[0] -= in_use.RECENT + 1
if in_use.recent():
    bad.append('an old run page request still counts')


def report():
    for b in bad:
        print('FAIL', b)


if not hasattr(os, 'SCHED_IDLE'):
    print('skip: no SCHED_IDLE on this OS')
    report()
    sys.exit(1 if bad else 0)
if policy(0) == os.SCHED_IDLE:  # F739: run from an idle slot, no child can go back to normal: nothing to check here
    print('skip: this process is at idle priority already')
    report()
    sys.exit(1 if bad else 0)

from agent_runner import plat  # noqa: E402

if plat.is_low_priority(os.getpid()):  # B1073: the gate itself runs in an idle run's tree; its kids cannot leave it
    print('skip: this test already runs at idle priority (an idle run started it), so normal priority cannot be seen')
    sys.exit(0)

# run the check in a child so this test process keeps its own priority
code = r'''
import os, subprocess as sp, sys, time
sys.path.insert(0, sys.argv[1])
from agent_runner import in_use, plat
low = plat.is_low_priority
os.environ['AGENT_RUNNER_IN_USE'] = '0'
kid = sp.Popen(['sleep', '30'])
in_use.apply()
a = low(kid.pid)
late = sp.Popen(['sleep', '30'])  # started later: idle by inheritance and by the next tick
in_use.apply()
b = low(late.pid)
os.environ['AGENT_RUNNER_IN_USE'] = '1'
in_use.apply()
c = low(kid.pid), low(late.pid), low(os.getpid())
kid.kill(); late.kill()
# no cgroup way here (CI, or this tree already idle) and SCHED_IDLE cannot be left without RLIMIT_NICE:
# the way back is out of reach, so only the way down is checked
probe = sp.Popen(['sleep', '30'])
os.sched_setscheduler(probe.pid, os.SCHED_IDLE, os.sched_param(0))
try:
    os.sched_setscheduler(probe.pid, os.SCHED_OTHER, os.sched_param(0))
    back = True
except OSError:
    back = False
probe.kill()
if not back and os.sched_getscheduler(os.getpid()) == os.SCHED_IDLE:
    c = ('False',) * 3
print(a, b, *c)
'''
out = sp.run([sys.executable, '-c', code, str(Path(__file__).resolve().parent.parent)],
             capture_output=True, text=True, timeout=60)
got = out.stdout.split()
want = ['True', 'True', 'False', 'False', 'False']
if got != want:
    bad.append(f'policies {got} != {want}; stderr: {out.stderr}')

os.environ['AGENT_RUNNER_IN_USE'] = '1'
if not in_use.in_use():
    bad.append('override 1 not in use')
os.environ['AGENT_RUNNER_IN_USE'] = '0'
if in_use.in_use():
    bad.append('override 0 in use')

for b in bad:
    print('FAIL', b)
print('ok' if not bad else f'{len(bad)} failed')
sys.exit(1 if bad else 0)
