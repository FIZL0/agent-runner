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


def test_forbidden_goes_by_hand():
    """B1143: a skipped check naming a resource the rules forbid files only a by-hand line."""
    from agent_runner import outcome_triage
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.root, c.run = Path(t), {'rules': ''}
        (c.root / 'AGENTS.md').write_text('# Rules\n- never start windows-vm: it eats the RAM.\n', encoding='utf-8')
        c.done.write_text('# Done\n- [x] **F23** Apollo support\n', encoding='utf-8')
        added = []
        old = outcome_triage._plan_add
        outcome_triage._plan_add = lambda argv: added.append(argv) or 'T99'
        try:
            outcome.on_done(c, 'F23', 'F23 x', outcome.from_flags(
                'fixed', ['run the Apollo test in windows-vm', 'headless screenshot of the page'], ['runner', 'runner']))
            outcome_triage.settle_hand(c, {'F23'})
            r = outcome._read(c, 'F23')
            if r:
                outcome_triage.settle(c, 'F23', r)
        finally:
            outcome_triage._plan_add = old
        check(not any('windows-vm' in ' '.join(a) for a in added), 'no follow-up task for the forbidden check')
        has(str(outcome.by_hand(c, {'F23'})), 'windows-vm', 'it is on the by-hand list')
        eq(outcome.forbidden(c), ['windows-vm'], 'the rules forbid windows-vm')
        check(not outcome.names_forbidden('headless screenshot of the page', ['windows-vm']), 'other checks untouched')


if __name__ == '__main__':
    sys.exit(report([test_whole_title, test_forbidden_goes_by_hand]))
