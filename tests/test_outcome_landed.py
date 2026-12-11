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


REPORT = ('**Done.** Rendered the report.\n\n**What changed**\n- the card shows a `short` summary\n- the rest is behind '
          '<details>\n\n' + 'More words about the change. ' * 30)


def test_report_markdown():
    """B1086: an outcome card's report renders its markdown (bold, bullets, paragraphs), the card a short summary."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **F5** e\n', encoding='utf-8')
        old = option_tasks._dir
        option_tasks._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            outcome.on_done(c, 'F5', 'F5 x', outcome.from_flags('partial', next='the page part', did='x'))
            f = c.notes('writeups', 'F5.md')
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(REPORT, encoding='utf-8')
            card = outcome.card(c, 'F5')
            check('**' not in card['said'] and len(card['said']) <= 200, f'short plain summary: {card["said"]!r}')
            h = card.get('report') or ''
            has(h, '<strong>Done.</strong>', 'bold')
            has(h, '<li>the card shows a <code>short</code> summary</li>', 'bullet')
            has(h, '<ul>', 'list')
            has(h, '&lt;details&gt;', 'escaped')
            check(h.count('<p>') >= 2, 'paragraphs')
        finally:
            option_tasks._dir = old


if __name__ == '__main__':
    sys.exit(report([test_landed_not_card, test_report_markdown]))
