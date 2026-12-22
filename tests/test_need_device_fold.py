"""F832: two tasks blocked on ssh mba are one Needs you item; mba back reopens both."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import need_device_fold as F, recheck, until  # noqa: E402

bad = 0


def check(c, what):
    global bad
    print(('ok   ' if c else 'FAIL ') + what)
    bad += not c


checks = {'F594': ['host:mba'], 'T198': ['host:mba'], 'F593': ['tool:iphone15'], 'X1': []}
row = lambda i, lab='BLOCKED': {'id': i, 'label': lab, 'title': i, 'ask': 'Turn on the MacBook Air',  # noqa: E731
                                'detail': {'notes': []}}
needs = [row('F594'), row('T198'), row('F593'), row('X1')]
folded = {}
out = F.fold_by_device(needs, of=lambda t: checks[t], folded=folded)
check([n['id'] for n in out] == ['F594', 'F593', 'X1'], 'two tasks on host:mba are one item')
check(out[0]['device'] == 'mba' and out[0]['folded'][0]['id'] == 'T198', 'the item names the device and lists the other')
check('mba' in out[0]['detail']['notes'][-1] and 'Turn on' in out[0]['detail']['notes'][-1], 'the note names the device and the fix')
check(folded == {'F594': ['T198']}, 'answering the item by hand answers the folded one too')
check(len(F.fold_by_device([row('F594'), row('X1')], of=lambda t: checks[t])) == 2, 'one alone is not folded')
d = [row('F594', 'DECIDE'), row('T198', 'DECIDE')]
check(len(F.fold_by_device(d, of=lambda t: checks[t])) == 2, 'a DECIDE is never folded by device')

# mba back: the recheck round reopens both
reopened = []
orig_asks, orig_of = recheck.P.asks, recheck.of
recheck.P.asks = lambda todo=None: [('BLOCKED', 'F594'), ('BLOCKED', 'T198'), ('BLOCKED', 'F593')]
recheck.of = lambda t, c=None: checks[t]
try:
    ran = []
    got = recheck.round_(run=lambda x: (ran.append(x), (until.PASSED if x == 'host:mba' else until.NOT_YET, ''))[1],
                         reopen=lambda t, n: reopened.append(t), c=object())
finally:
    recheck.P.asks, recheck.of = orig_asks, orig_of
check(sorted(got) == ['F594', 'T198'] and ran.count('host:mba') == 1, 'mba back reopens both, probed once')
sys.exit(1 if bad else 0)
