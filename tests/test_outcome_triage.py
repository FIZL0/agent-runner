"""F735: outcome items that need no decision never reach Needs you: a check the runner can run is queued as a check
task, what is left is queued (or a filed follow-up linked), a bug never reproduced is one plain by-hand line, and an
existing backlog is cleared the same way; only a real by-hand step reaches the person, in plain words."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import option_tasks, outcome, outcome_triage  # noqa: E402

F = outcome.from_flags


def test_rule():
    check(outcome_triage.machine_checkable('headless chromium screenshot of the page'), 'a screenshot: the runner')
    check(outcome_triage.machine_checkable('ttyd terminal shows the line'), 'ttyd: the runner')
    check(not outcome_triage.machine_checkable('tap the button on the iPhone'), 'a phone: a person')
    check(not outcome_triage.machine_checkable('run the test on the real device'), 'a device: a person')
    eq(outcome_triage.plain('Tap Save (B12) after `x` in 1a2b3c4d'), 'Tap Save after x in', 'no ids, hashes, code')
    eq(outcome_triage.plain('the ttyd page on the phone'), 'the terminal page on the phone', 'no ttyd')
    check(not outcome_triage.machine_checkable('the logic of the magic menu on the phone'), 'no CI in logic')


def test_backlog():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n' + ''.join(f'- [x] **{i}** task {i}\n' for i in
                                               ('F1', 'F2', 'B3', 'F4', 'F5', 'F6')), encoding='utf-8')
        added = []
        old = option_tasks._dir, outcome_triage._plan_add
        option_tasks._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        outcome_triage._plan_add = lambda argv: added.append(argv) or f'T{100 + len(added)}'
        try:
            outcome.on_done(c, 'F1', 'F1 x', F('fixed', skipped=['headless screenshot of the list'], by=['runner']))
            outcome.on_done(c, 'F2', 'F2 x', F('partial', next='the page part'))
            outcome.on_done(c, 'B3', 'B3 x', F('fixed', reproduced='no', leftover='', next='maybe more'))
            outcome.on_done(c, 'F4', 'F4 x', F('fixed', leftover='the phone keeps the test build'))
            outcome.on_done(c, 'F5', 'F5 x', F('fixed', skipped=['chromium screenshot', 'tap Save on the iPhone (F5)'],
                                               by=['person', 'device']))
            ids = [r[1] for r in outcome.asks(c)]
            eq(sorted(ids), ['outcome-by-hand'], 'only real by-hand steps are left (F791: a leftover alone is a log line)')
            eq(len(added), 3, f'a check task for F1 and F5, the next try for F2; got {added}')
            check(added[0][0] == 'T' and '--after' in added[0], 'a check task after its task')
            card = outcome.card(c, outcome.HAND)
            eq(card['checks'], ['iPhone:', 'task F5: tap Save on the iPhone', 'Anywhere:',
                                'task B3: Try it again and see that the bug is gone: it was never seen on the build'],
               'plain steps a person must do, no ids, under device headings')
            n = len(added)
            outcome.asks(c)
            eq(len(added), n, 'settled once, not queued again')
        finally:
            option_tasks._dir, outcome_triage._plan_add = old


def test_settled_not_card_again():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **F7** t\n', encoding='utf-8')
        c.notes('outcome', 'F7.json').write_text(json.dumps({'result': 'not possible', 'checks': [], 'asked': 't'}))
        outcome_triage._plan_add, old = (lambda argv: ''), outcome_triage._plan_add
        try:
            eq([r[1] for r in outcome.asks(c)], ['outcome-F7'], 'not possible with nothing to try: the person decides')
        finally:
            outcome_triage._plan_add = old


def test_left_behind():
    """F791: an outcome whose only item is something left behind files no Needs-you item; it is kept in history."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **F8** t\n', encoding='utf-8')
        outcome_triage._plan_add, old = (lambda argv: ''), outcome_triage._plan_add
        try:
            outcome.on_done(c, 'F8', 'F8 x', F('fixed', leftover='a caffeinate that ends by itself in an hour'))
            eq([r[1] for r in outcome.asks(c)], [], 'no Needs-you card for a left-behind outcome')
            h = json.loads(c.notes('outcome-history', 'F8.json').read_text())
            check('caffeinate' in h.get('left_behind', ''), f'kept in history, got {h}')
            check(outcome_triage.left_behind_only({'result': 'fixed', 'leftover': 'x'}), 'leftover alone')
            check(not outcome_triage.left_behind_only({'result': 'partial', 'leftover': 'x'}), 'partial still asks')
        finally:
            outcome_triage._plan_add = old


def test_by_device():
    """F747: a check a configured tool can run is refused for the by-hand list; the rest group by device, with a hint."""
    tools = {'iphone15': {'label': 'iPhone 15 Pro', 'check': 'true'}}
    why = outcome.tool_refusal(['tap Save on the iPhone 15 Pro'], ['device'], tools)
    check(why and 'iPhone 15 Pro' in why, f'the tool is named, got {why}')
    check(outcome.tool_refusal(['tap Save on the iPhone 15 Pro: tried iPhone 15 Pro, it is broken'], ['device'], tools)
          is None, 'a check that says what was tried passes')
    check(outcome.tool_refusal(['listen to the speaker'], ['person'], tools) is None, 'no tool: no refusal')
    rows = [('F1', 'a', 'tap Save on the iPhone 15 Pro'), ('F2', 'b', 'read the page by eye'), ('F3', 'c', 'the Android back key')]
    groups = outcome.hand_groups(rows, tools)
    eq([d for d, _ in groups], ['iPhone 15 Pro', 'Anywhere', 'Android phone'], 'device headings')
    eq(outcome.hand_hint(rows, tools), '3 checks to try by hand: 1 on iPhone 15 Pro, 1 anywhere, 1 on Android phone',
       'the closed card\'s hint line')
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **F9** t\n', encoding='utf-8')
        outcome.keep_by_hand(c, 'F9', ['tap the button on the phone'], 't')
        rows = [r for r in outcome.asks(c) if r[1] == 'outcome-by-hand']
        eq(rows[0][3], '1 check to try by hand: 1 on Phone', 'the closed card shows the hint')


if __name__ == '__main__':
    sys.exit(report([test_rule, test_backlog, test_settled_not_card_again, test_left_behind, test_by_device]))
