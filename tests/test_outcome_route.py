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


if __name__ == '__main__':
    sys.exit(report([test_next_try_once, test_runner_checks_routed]))
