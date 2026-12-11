"""B1053: an outcome item under Needs you carries its task's whole title, not one cut at 200 characters or its first
sentence, so the opened card can show it whole."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, has, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import option_tasks, outcome  # noqa: E402

LONG = ('Needs you item title is cut short. ' + 'Second sentence words ' * 12).strip()


def test_whole_title():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text(f'# Done\n- [x] **B523** {LONG} (user 2026-01-01: \'x\') | files: app.py\n', encoding='utf-8')
        old = option_tasks._dir
        option_tasks._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            outcome.on_done(c, 'B523', 'B523 no way', outcome.from_flags('not-possible'))
            rows = [r for r in outcome.asks(c) if r[1] == 'outcome-B523']
            eq(rows[0][5], LONG, 'the whole title, without its | fields and dated aside')
        finally:
            option_tasks._dir = old
    eq(outcome.whole_title('**Fix** the `x` thing. More | files: a'), 'Fix the x thing. More', 'whole_title')


def test_landed_not_card():
    """F720: a fixed task with only --next, or a bug not reproduced with nothing left, is a Landed line, no card;
    a partial one's card is titled with what is left; no 'Fix it' where nothing was found wrong."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **F1** a\n- [x] **B2** b\n- [x] **F3** c\n- [x] **B4** d\n', encoding='utf-8')
        old = option_tasks._dir
        option_tasks._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            outcome.on_done(c, 'F1', 'F1 x', outcome.from_flags('fixed', next='more later', did='added the list'))
            eq(outcome.card(c, 'F1'), {}, 'fixed with --next: no card')
            eq(outcome.landed_did(c, 'F1'), 'added the list', 'its Landed line')
            outcome.on_done(c, 'B2', 'B2 x', outcome.from_flags('fixed', did='not reproduced, no code changed', reproduced='no'))
            eq(outcome.card(c, 'B2'), {}, 'not reproduced, nothing left: no card')
            outcome.on_done(c, 'F3', 'F3 x', outcome.from_flags('partial', next='the page part', did='the model'))
            eq(outcome.card(c, 'F3')['summary'], 'Left to do: the page part', 'titled with what is left')
            outcome.on_done(c, 'B4', 'B4 x', outcome.from_flags('fixed', did='no bug', reproduced='no', leftover='a log file'))
            check('Fix it' not in outcome.card(c, 'B4')['options'], 'no Fix it on a not-reproduced card')
            has(outcome.fix_text('B4', {'asked': 'Fix the release', 'result': 'partial'}), 'Finish what B4 left', 'no Fix Fix')
            check('Fix the release' not in outcome.fix_text('B4', {'asked': 'Fix the release'}), 'title not repeated')
        finally:
            option_tasks._dir = old


def test_next_try_once():
    eq(outcome.next_try('Next try at Next try at Research x', 'F9'), 'Next try at Research x (F9): ', 'no stacked prefix')
    eq(outcome.next_try('Next try at Research x (R1): try y', 'F9'), 'Next try at Research x (F9): ', 'the first subject, not the old head')
    eq(outcome.next_try('Research x', 'R1'), 'Next try at Research x (R1): ', 'plain title')


def test_runner_checks_routed():
    """F745: a CI check and a check with a filed follow-up make no card."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **F5** a\n- [x] **F6** b\n- [x] **F7** c\n', encoding='utf-8')
        c.todo.write_text('# TODO\n- [ ] **F8** the rest\n', encoding='utf-8')
        old = option_tasks._dir
        option_tasks._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            said = outcome.on_done(c, 'F5', 'F5 x', outcome.from_flags('fixed', ['the CI run on GitHub'], ['runner']))
            eq(outcome.card(c, 'F5'), {}, 'a CI check: no card')
            has(said, 'left to CI', 'says where the check went')
            outcome.on_done(c, 'F6', 'F6 x', outcome.from_flags('partial', ['the page on a wide screen'], ['runner'],
                                                                 filed='F8'))
            check('the page on a wide screen' in c.todo.read_text(encoding='utf-8'), 'the check is on F8')
            check(not (outcome.card(c, 'F6').get('summary') or '').count('not checked'), 'no card for that check')
            outcome.on_done(c, 'F7', 'F7 x', outcome.from_flags('fixed', ['the dark theme look'], ['runner']))
            check(outcome.card(c, 'F7'), 'any other runner check still makes a card')
        finally:
            option_tasks._dir = old


if __name__ == '__main__':
    sys.exit(report([test_whole_title, test_landed_not_card, test_next_try_once, test_runner_checks_routed]))
