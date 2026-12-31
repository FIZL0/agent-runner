"""F925: the run loop calls nightly_full.nightly once a day when [run] merge_test is false."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from agent_runner import loop, nightly_full  # noqa: E402
class _C:
    run = {}
    root = '/tmp'


C = loop.C = _C()

fails = []
calls = []
nightly_full.nightly = lambda root, test, **kw: calls.append((test, kw['day'])) or 'green'
import agent_runner.config as cfg  # noqa: E402
cfg.main_checkout = lambda root: '/tmp'
run = lambda f: f()  # noqa: E731

saved = dict(C.run)
try:
    C.run['test'] = 'true'
    C.run['merge_test'] = True
    if loop.nightly_full_tick(run) or calls:
        fails.append('ran with merge_test true')
    C.run['merge_test'] = False
    if not loop.nightly_full_tick(run) or len(calls) != 1:
        fails.append(f'first tick of the day did not run: {calls}')
    loop.nightly_full_tick(run)
    loop.nightly_full_tick(run)
    if len(calls) != 1:
        fails.append(f'ran more than once a day: {calls}')
    loop.NIGHTLY_DAY[0] = '2000-01-01'  # a new day
    loop.nightly_full_tick(run)
    if len(calls) != 2 or calls[1][1] != time.strftime('%Y-%m-%d'):
        fails.append(f'next day did not run: {calls}')
    C.run['test'] = ''
    loop.NIGHTLY_DAY[0] = ''
    if loop.nightly_full_tick(run):
        fails.append('ran with no test')
finally:
    C.run.clear()
    C.run.update(saved)

for f in fails:
    print('FAIL', f)
print('ok' if not fails else 'FAILED')
sys.exit(1 if fails else 0)
