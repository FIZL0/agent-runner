"""F720: Landed rows and outcome cards."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, has, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import option_tasks, outcome  # noqa: E402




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


if __name__ == '__main__':
    sys.exit(report([test_landed_not_card]))
