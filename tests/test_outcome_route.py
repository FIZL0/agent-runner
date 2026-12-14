"""B1081, F745: next-try titles and runner checks routed."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, has, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import option_tasks, outcome  # noqa: E402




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


def test_check_follow_up_once():
    """B1142: a Run the check follow-up that skips its check again files no further task: the check goes by hand."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **T38** Run the check T28 (x) skipped: the phone look. Check: the phone look\n',
                          encoding='utf-8')
        c.todo.write_text('# TODO\n', encoding='utf-8')
        old = option_tasks._dir
        option_tasks._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            said = outcome.on_done(c, 'T38', 'T38 x', outcome.from_flags('check skipped', ['the phone look'], ['runner']))
            eq(outcome.card(c, 'T38'), {}, 'no card, so settle files no Run the check task')
            eq([r[2] for r in outcome.by_hand(c, {'T38'})], ['the phone look'], 'the check is on the by-hand list')
            has(said, 'by-hand', 'says so')
            eq(c.todo.read_text(encoding='utf-8'), '# TODO\n', 'no new task filed')
        finally:
            option_tasks._dir = old


if __name__ == '__main__':
    sys.exit(report([test_next_try_once, test_runner_checks_routed, test_check_follow_up_once]))
