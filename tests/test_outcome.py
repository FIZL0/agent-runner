"""B1053: an outcome item under Needs you carries its task's whole title, not one cut at 200 characters or its first
sentence, so the opened card can show it whole."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import eq, report  # noqa: E402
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


if __name__ == '__main__':
    sys.exit(report([test_whole_title]))
