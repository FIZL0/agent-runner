"""F806: a parked merge's Needs you item lists its attempts a line each, with no cut paths, and the items folded into it
('Also waits on this') read as body text.

    python3 tests/test_needs.py
"""
from __future__ import annotations

import re
from pathlib import Path

from _check import check, eq, report
from _web import logic_js
from agent_runner import need_detail as N
from agent_runner import park_why as PW

CUT = 'no repair: the repair session committed nothing; its reason is in /home/ryc'
REASONS = ['its gate failed: Automatic merge failed; fix conflicts and then commit the result.)',
           'its gate failed: FAILED or timed out: tests/test_control.py'] * 2 + \
          ['its gate failed: Automatic merge failed; fix conflicts and then commit the result.)'] * 2
WIPS = ['wip/F767g'] + [f'wip/F767g-{i}' for i in range(2, 7)]
ASK = ('DECIDE: F767g failed its merge 6 times (parked as wip/F767g-5, wip/F767g-6): merge one by hand, change the task, '
       'or drop it; `plan unblock F767g` starts it again. Why: '
       + '; '.join(f'{w}: {r}; {CUT}' for w, r in zip(WIPS, REASONS)) + ' (asked 2026-12-13 14:39)')
LEDGER = '\n'.join(f'- 12:00 F767g: not merged, parked as {w} — {r}; no repair: the repair session committed nothing; '
                   f'its reason is in /home/rycs/repos/agent-runner/.runner/repair-{i}.log' for i, (w, r) in enumerate(zip(WIPS, REASONS)))


def test_attempts() -> None:
    rows = PW.attempts(ASK, PW.ledger_reasons('F767g', LEDGER))
    eq(len(rows), 6, 'six attempts, six lines')
    eq([r['kind'] for r in rows], ['conflict', 'test', 'conflict', 'test', 'conflict', 'conflict'], 'each cause')
    eq(rows[1]['line'], 'Attempt 2: tests/test_control.py failed; no repair: the repair session committed nothing',
       'one short line: attempt, cause, repair')
    eq(PW.card_line(ASK).split(' Why: ')[1], '4 conflicts, 2 test failures.', 'the card says the causes counted')
    check('/home' not in PW.card_line(ASK), 'no cut path on the card')
    check(not any('/home' in r['line'] for r in rows), 'no path in a line')
    eq(rows[0]['paths'], ['/home/rycs/repos/agent-runner/.runner/repair-0.log'], 'the whole path, from the ledger')
    eq(PW.counted(rows), '4 conflicts, 2 test failures', 'repeated causes counted')
    check('Why:' not in PW.without_why(ASK) and '(asked' in PW.without_why(ASK), 'the wall of text is gone from the ask')
    eq(PW.attempts('DECIDE: pick one', {}), [], 'no parked merge: no attempts')
    plain = PW.attempts(ASK)
    check(all(r['paths'] == [] and '/home' not in r['line'] for r in plain), 'without the ledger: no cut path shown')


def test_render() -> None:
    rows = PW.attempts(ASK, PW.ledger_reasons('F767g', LEDGER))
    d = {k: [] for k in ('lead', 'steps', 'expect', 'shots')}
    d.update(said='Choose', where='', title='T', summary='s', question='s', text='', session='', project='',
             why=[f'Failed 6 times: {PW.counted(rows)}.'], attempts=rows,
             notes=['Also waits on this: Another task (B1) ' + 'with a long reason ' * 20 + '; it reopens with your answer.'])
    html = logic_js([['needBody', {'id': 'F767g', 'label': 'DECIDE', 'ask': 'x', 'title': 'T', 'age': '1m', 'detail': d}, '']])[0]
    lis = re.findall(r'<ul class="tries">(.*?)</ul>', html, re.S)
    check(lis and lis[0].count('<li>') == 6, 'six list lines', html[:600])
    check('/home/ryc<' not in html and '/home/ryc;' not in html, 'no cut path')
    check('<details class="trypaths">' in html, 'full paths behind a details fold')
    check('<h3>Also waits on this</h3>' in html and 'class="clamp2"' in html and 'Show more' in html, 'waits-on: heading, 2 lines, show more')


def test_css() -> None:
    css = (Path(N.__file__).parent / 'page' / '011-needtries.css').read_text(encoding='utf-8')
    check(re.search(r'\.waitson \.waitmore\{color:var\(--fg\)\}', css), 'the waits-on block uses the body text colour')
    check('line-clamp:2' in css, 'cut to 2 lines')


if __name__ == '__main__':
    raise SystemExit(report([test_attempts, test_render, test_css]))
