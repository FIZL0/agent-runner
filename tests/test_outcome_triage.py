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


def test_reachable():
    """F846: checks on a NAS, a Mac, a boot option, a simulator or a wip/ branch are the agent's."""
    m = outcome_triage.machine_checkable
    for ch in ('Rate limits answer 429 behind the NAS\'s Nginx Proxy Manager',
               'Compare the signed shortcut on the Mac with the one built here',
               'Boot with ipv6.disable=1 and see the app still connects',
               'Swipe-delete a row with the server unreachable in the iPhone simulator',
               'Land the code R1 left on wip/R1'):
        check(m(ch), f'agent: {ch}')
    for ch in ('Send the shortcut from the iPhone and see it arrive', 'The iMessage link preview shows the picture'):
        check(not m(ch), f'person: {ch}')
    check('Land the code' in outcome_triage.check_text('R1', 'x', 'wip/R1'), 'wip/ is landed as a task')
    check('every machine' in outcome_triage.check_text('F1', 'x', 'on the Mac'), 'reachable hosts tried')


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


def test_stale_and_triage():
    """F799: a by-hand check waiting on a task that has landed is dropped; past by_hand_max one triage task is queued."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **F20** t\n- [x] **F31** apk\n', encoding='utf-8')
        added = []
        outcome_triage._plan_add, old = (lambda argv: added.append(argv) or f'T{200 + len(added)}'), outcome_triage._plan_add
        try:
            outcome.keep_by_hand(c, 'F20', ['tap Play on the phone: no APK until F31 lands', 'tap Stop on the phone'], 't')
            outcome.asks(c)
            eq([r[2] for r in outcome.by_hand(c)], ['tap Stop on the phone'], 'the stale check is dropped')
            ids = [f'F{40 + i}' for i in range(11)]
            c.done.write_text('# Done\n' + ''.join(f'- [x] **{i}** t\n' for i in ids), encoding='utf-8')
            for i in ids:
                outcome.keep_by_hand(c, i, [f'tap button {i} on the phone'], 't')
            outcome.asks(c)
            tri = [a for a in added if 'Triage' in a[1]]
            eq(len(tri), 1, f'11 checks: one triage task, got {added}')
            eq(outcome.by_hand(c), [], 'no longer list while the triage task is open')
            outcome.asks(c)
            eq(len([a for a in added if 'Triage' in a[1]]), 1, 'queued once')
        finally:
            outcome_triage._plan_add = old


def test_leftover_beside_hand_and_next():
    """B1192: a leftover never makes a card beside by-hand checks, a next idea, or a partial whose follow-ups are filed
    (lumen T75); an acted file with only a leftover is closed into history too."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n' + ''.join(f'- [x] **{i}** t\n' for i in ('T75', 'F76', 'F77', 'T50')), encoding='utf-8')
        c.todo.write_text('# TODO\n- [ ] **T80** follow\n', encoding='utf-8')
        outcome_triage._plan_add, old = (lambda argv: ''), outcome_triage._plan_add
        try:
            line = outcome.on_done(c, 'T75', 'T75 x', F('partial', filed='T80', skipped=['open the app on the MacBook Air'],
                                                      by=['device'], leftover='a build folder on the MacBook Air'))
            check('T75 lists under Needs you' in line, f'a partial still says it may ask, got {line}')
            l76 = outcome.on_done(c, 'F76', 'F76 x', F('fixed', next='maybe a cache', leftover='a temp install'))
            check('not under Needs you' in l76 and 'lists under' not in l76, f'no card promised, got {l76}')
            c.notes('outcome', 'F77.json').write_text(json.dumps({'result': 'fixed', 'checks': [], 'leftover': 'old dir',
                                                                 'settled': True, 'acted': True, 'asked': 't'}))
            ids = [r[1] for r in outcome.asks(c)]
            eq(sorted(ids), ['outcome-by-hand'], 'no leftover card, only the by-hand list')
            for i, w in (('T75', 'build folder'), ('F76', 'temp install'), ('F77', 'old dir')):
                h = json.loads(c.notes('outcome-history', f'{i}.json').read_text())
                check(w in h.get('left_behind', ''), f'{i} kept in history with left_behind, got {h}')
            check('maybe a cache' in json.loads(c.notes('outcome-history', 'F76.json').read_text()).get('next', ''),
                  'next stays in history')
            check(any('MacBook' in r[2] for r in outcome.by_hand(c)), 'by-hand check listed')
            c.notes('outcome', 'T50.json').write_text(json.dumps({'result': 'not possible', 'checks': [], 'leftover': 'x',
                                                                 'asked': 't'}))
            check('outcome-T50' in [r[1] for r in outcome.asks(c)], 'not possible keeps its card')
        finally:
            outcome_triage._plan_add = old


def test_follow_up_covers():
    """B1278: a card or by-hand check that a queued, blocked or landed follow-up covers closes; a mention does not."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.todo.write_text('# TODO\n- [ ] **B698** Next try at Fix the timer (B695): another way | files: a.py\n'
                          '- [ ] **F900** Look at B700 again for context\n', encoding='utf-8')
        c.done.write_text('# Done\n' + ''.join(f'- [x] **{i}** t\n' for i in ('B695', 'B711', 'B700', 'B768')) +
                          "- [x] **B716** Use the system alert and drop B711's own expiry alert\n"
                          '- [x] **B768a** Check the replacement on the phone\n', encoding='utf-8')
        outcome_triage._plan_add, old = (lambda argv: ''), outcome_triage._plan_add
        try:
            for i in ('B695', 'B711', 'B700'):
                c.notes('outcome', f'{i}.json').write_text(json.dumps(
                    {'result': 'not possible', 'checks': [], 'asked': 't', 'settled': True, 'acted': True}))
            outcome.keep_by_hand(c, 'B768', ['tap the timer on the iPhone and see it ring'], 't')
            outcome.keep_by_hand(c, 'B768a', ['on the iPhone the timer rings when tapped'], 't')
            ids = [r[1] for r in outcome.asks(c)]
            check('outcome-B695' not in ids, f'a queued next try closes the card, got {ids}')
            check('outcome-B711' not in ids, f'a landed task that drops it closes the card, got {ids}')
            check('outcome-B700' in ids, f'a mere mention keeps the card, got {ids}')
            h = json.loads(c.notes('outcome-history', 'B695.json').read_text())
            check('B698' in h.get('why', ''), f'history names the follow-up, got {h}')
            eq([r[0] for r in outcome.by_hand(c)], ['B768a'], "the landed follow-up's checks replace the first task's")
        finally:
            outcome_triage._plan_add = old


def test_unusable_follow_ups():
    """B1320: no follow-up nobody can use (openwhispr-local T14/T15, F45/F48, six triage sessions)."""
    r = outcome_triage.reachable
    check(not r('needs an iPhone on iOS 17; tried the simulator, VoiceOver is checked by ear'),
          'a simulator only named as already tried is not reachable')
    check(not r('needs an iPhone on iOS 17: the simulator has no VoiceOver speech'), 'simulator said to lack it')
    check(r('Swipe-delete a row in the iPhone simulator'), 'a real Simulator check stays the agent\'s')
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **T14** t\n- [x] **F45** t\n', encoding='utf-8')
        added = []
        outcome_triage._plan_add, old = (lambda argv: added.append(argv) or f'T{300 + len(added)}'), outcome_triage._plan_add
        try:
            outcome.keep_by_hand(c, 'T14', ['headless screenshot of the settings page'], 'Run the check F12 skipped: x')
            outcome_triage.settle_hand(c, {'T14'})
            eq([a for a in added if a and a[0] == 'T'], [], 'a check follow-up gets no second follow-up (B1142)')
            o = outcome_triage.settle(c, 'F45', {'result': 'not possible', 'next': 'Look again if Apple gives keyboards a call'}, 'x')
            eq(added[1:], [], f'no retry that waits on an outside event, got {added}')
            check('Apple' in o.get('note', ''), f'the idea is noted in history, got {o}')
            check(not outcome.needs_person(o), 'no card for it')
        finally:
            outcome_triage._plan_add = old
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        ids = [f'F{40 + i}' for i in range(11)]
        c.done.write_text('# Done\n' + ''.join(f'- [x] **{i}** t\n' for i in ids), encoding='utf-8')
        added = []
        outcome_triage._plan_add, old = (lambda argv: added.append(argv) or f'T{400 + len(added)}'), outcome_triage._plan_add
        try:
            for i in ids:
                outcome.keep_by_hand(c, i, [f'tap button {i} on the phone'], 't')
            outcome.asks(c)
            tri = [a for a in added if 'Triage' in a[1]]
            check(tri and 'at most 5 ' in tri[0][1], f'triage trims to half of by_hand_max, got {tri}')
        finally:
            outcome_triage._plan_add = old


if __name__ == '__main__':
    sys.exit(report([test_rule, test_reachable, test_backlog, test_settled_not_card_again, test_left_behind, test_by_device, test_stale_and_triage, test_leftover_beside_hand_and_next, test_follow_up_covers, test_unusable_follow_ups]))
