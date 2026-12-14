"""B1053: an outcome item carries its task's whole title."""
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


def test_by_hand_shorter():
    """F794: duplicate checks collapse, and a check a configured shared tool can run becomes a task."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.run = {'tools': {'iphone15': {'label': 'iPhone 15 Pro'}}}
        added = []
        old = outcome._hand_add
        outcome._hand_add = lambda argv: (added.append(argv), 'T99')[1]
        try:
            outcome.keep_by_hand(c, 'F1', ['Tap the button on the TV.', 'look on the iPhone 15 Pro'], 'a')
            outcome.keep_by_hand(c, 'F2', ['tap the button on the TV'], 'b')
            outcome.keep_by_hand(c, 'F3', ['the iPhone 15 Pro, tried iphone15: it was off'], 'c')
        finally:
            outcome._hand_add = old
        rows = outcome.by_hand(c, {'F1', 'F2', 'F3'})
        eq([r[2] for r in rows], ['Tap the button on the TV.', 'the iPhone 15 Pro, tried iphone15: it was off'],
           'the duplicate once, the tool check gone')
        eq(len(added), 1, 'one task for the tool check')
        has(added[0][1], 'iPhone 15 Pro', 'the task names the tool')
        eq([d for d, _ in outcome.hand_groups(rows, c.run['tools'])], ['TV', 'iPhone 15 Pro'], 'grouped by device')


if __name__ == '__main__':
    sys.exit(report([test_whole_title, test_by_hand_shorter]))
