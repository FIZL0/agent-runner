"""F836: one Needs you card and one push per missing device."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import need_device_card as M, outcome_fold, web_push  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


DEVS = {'t490': 'ThinkPad T490', 'iphone15': 'iPhone 15 Pro'}


def plan():
    return [
        {'id': 'tool-t490', 'label': 'BLOCKED', 'title': 't490 is missing', 'detail': {}},
        {'id': 'until-tool:t490', 'label': 'BLOCKED', 'title': 'waits for t490'},
        {'id': 'T48', 'label': 'BLOCKED', 'title': 'Bench', 'ask': 'BLOCKED: Turn on the ThinkPad T490 to bench'},
        {'id': 'F9', 'label': 'CONFIRM', 'title': 'Check the split screen by hand on the ThinkPad T490'},
        {'id': 'F10', 'label': 'DECIDE', 'title': 'Pick a colour', 'options': ['a', 'b']},
    ]


def test_one_card():
    out = outcome_fold.fold_same_cause(plan(), DEVS)
    out = M.device_cards(out, DEVS, {})
    cards = [n for n in out if n.get('device')]
    check('one card for the device', len(cards) == 1)
    check('the decide stays its own', any(n['id'] == 'F10' for n in out) and len(out) == 2)
    c = cards[0]
    check('title says connect and count: ' + c['title'], c['title'] == 'Connect ThinkPad T490: 2 tasks wait')
    ids = {f['id'] for f in c.get('folded') or []} | {c['id']}
    check('lists every item inside', {'tool-t490', 'until-tool:t490', 'T48', 'F9'} <= ids)


def test_one_push():
    sent = []
    with tempfile.TemporaryDirectory() as d:
        p = web_push.Pusher(Path(d) / 'push.json', sender=lambda *a: 201)
        p.data['subs'] = [{'endpoint': 'x'}]
        p.send = lambda payload: sent.append(payload) or 1
        p.notice({'needs': []})
        out = M.device_cards(outcome_fold.fold_same_cause(plan()[:2], DEVS), DEVS, {})
        p.notice({'needs': out})
        out = M.device_cards(outcome_fold.fold_same_cause(plan()[:4], DEVS), DEVS, {})
        p.notice({'needs': out})
    check(f'one push for four items ({len(sent)})', len(sent) == 1)


test_one_card()
test_one_push()
sys.exit(1 if fails else 0)
