"""F655: the daily Needs you digest (digest.py): its line, card, push once a day, Take all recommended, Close."""
import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import digest as D  # noqa: E402

DEC = {'label': 'DECIDE', 'id': 'F1', 'ask': 'Ship the small one?', 'age': '9d',
       'answers': [{'label': 'Small (recommended)', 'value': 'Small'}, {'label': 'Full', 'value': 'Full'}]}
PLAIN = {'label': 'DECIDE', 'id': 'F2', 'ask': 'Which?', 'age': '2h',
         'answers': [{'label': 'A', 'value': 'A'}, {'label': 'B', 'value': 'B'}]}
BLK = {'label': 'BLOCKED', 'id': 'B3', 'ask': 'Log in', 'age': '8d', 'answers': [{'label': 'Done', 'value': 'Done'}]}
needs = [DEC, PLAIN, BLK]

eq([D.age_minutes(a) for a in ('now', '5m', '2h', '3d', '')], [0, 5, 120, 4320, 0], 'ages parse')
eq(D.recommended(DEC), 'Small', 'a recommended answer is found')
eq(D.recommended(PLAIN), '', 'no recommended answer')
eq(D.recommended(BLK), '', 'only a DECIDE has one')
s = D.summary(needs)
eq(s['line'], 'Needs you: 3 items, 2 older than a week. 1 item has a recommended answer.', 'the line')
eq([r['id'] for r in s['recs']], ['F1'], 'recs')
eq(D.summary([PLAIN])['line'], 'Needs you: 1 item.', 'short line')

eq([D.hour_of(v) for v in (9, '7', 'off', False, 30, 'x')], [9, 7, None, None, None, None], 'hour setting')

morn, eve = dt.datetime(2026, 1, 2, 7), dt.datetime(2026, 1, 2, 10)
check(D.card(needs, 9, morn, {}) is None, 'no card before the hour')
check(D.card(needs, 9, eve, {})['count'] == 3, 'a card after the hour')
check(D.card(needs, 9, eve, {'closed': '2026-01-02'}) is None, 'closed today: no card')
check(D.card(needs, 9, eve, {'closed': '2026-01-01'}) is not None, 'closed yesterday: a card again')
check(D.card([], 9, eve, {}) is None, 'nothing needs you: no card')
check(D.card(needs, None, eve, {}) is None, 'off: no card')

st = {}
eq(D.push_due(needs, 9, morn, st), '', 'no push before the hour')
check(D.push_due(needs, 9, eve, st).startswith('Needs you: 3'), 'a push after the hour')
eq(D.push_due([], 9, eve, st), '', 'nothing needs you: no push, the day not used up')
D.mark_sent(st, eve)
eq(D.push_due(needs, 9, eve, st), '', 'once a day')
eq(D.push_due(needs, 9, eve + dt.timedelta(days=1), st)[:9], 'Needs you', 'again the next day')

calls = []
r = D.take_all(needs, lambda tid, v, button=False: calls.append((tid, v, button)) or {'ok': True})
eq(calls, [('F1', 'Small', True)], 'take all answers only the recommended, as a button')
check(r['ok'] and '1 item' in r['out'], 'take all says how many', r)
eq(D.take_all([PLAIN], lambda *a, **k: {'ok': True})['out'], 'No item has a recommended answer.', 'none to take')
r = D.take_all(needs, lambda *a, **k: {'ok': False})
check(not r['ok'] and 'F1' in r['out'], 'a failed answer is named', r)

with tempfile.TemporaryDirectory() as d:
    p = Path(d) / 'x' / D.FILE
    D.save(p, {'sent': '2026-01-02'})
    eq(D.load(p), {'sent': '2026-01-02'}, 'state kept')
    eq(D.load(Path(d) / 'none.json'), {}, 'no state')

page = (Path(__file__).resolve().parents[1] / 'agent_runner/page/099-digest.js').read_text()
check('digest_take' in page and 'digest_close' in page, 'the page card sends both actions')
chats = (Path(__file__).resolve().parents[1] / 'agent_runner/page/090-chats_tail.js').read_text()
check('digestCard()' in chats, 'Needs you draws the digest card')

# B1049: the card follows the items shown: none listed (or none with a recommended answer), no Close-only card
from _web import logic_js  # noqa: E402
dg = {'count': 3, 'old': 2, 'recs': [{'id': 'F1', 'value': 'Small', 'ask': 'Ship?'}], 'line': 'Needs you: 3 items.'}
got = logic_js([['digestShown', dg, []], ['digestShown', {**dg, 'recs': []}, [{'id': 'F1'}]],
                ['digestShown', dg, [{'id': 'F1'}, {'id': 'F2'}]], ['digestShown', dg, [{'id': x} for x in ('F1', 'F2', 'B3')]],
                ['digestShown', None, [{'id': 'F1'}]]])
eq(got[0], None, 'no items shown: no digest card (was "1 item" over "Nothing needs you.")')
eq(got[1], None, 'no recommended answer: no Close-only card')
eq((got[2] or {}).get('line'), 'Needs you: 2 items. 1 item has a recommended answer.', 'the line counts the items shown')
eq((got[3] or {}).get('line'), 'Needs you: 3 items.', "the run's line stays while its count holds")
eq(got[4], None, 'no digest')
check('data-k="n:needs"' in chats, "Home's Needs you heading counts its items")

raise SystemExit(report([]))
