"""F570: a task's outcome on done: anything but fixed, a skipped check or leftover state asks the person."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, has, report  # noqa: E402

from agent_runner import option_tasks, outcome  # noqa: E402


class Conf:
    def __init__(self, d: Path):
        self.d = d
        self.todo, self.done = d / 'TODO.md', d / 'DONE.md'
        self.todo.write_text('# TODO\n', encoding='utf-8')
        self.done.write_text('# Done\n- [x] **B523** Choose button on the phone | files: app.py\n'
                             '- [x] **B9** Fixed thing\n', encoding='utf-8')
        self.journal = d / 'journal'
        (self.journal / '2026-01-01-b523-choose').mkdir(parents=True)
        (self.journal / '2026-01-01-b523-choose' / 'notes.md').write_text(
            '# B523\nTried the picker; no way found.\n\n**Next:** try the share sheet instead\n', encoding='utf-8')

    def notes(self, *parts):
        p = self.d / 'notes' / Path(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


def test_parse():
    eq(outcome.parse('B1 x\n\nreview: nothing')['result'], 'fixed', 'no result line reads as fixed')
    o = outcome.parse('B1 x\nresult: check skipped: Chromium screenshot\nleftover: phone keeps the build')
    eq(o['checks'], ['Chromium screenshot'], 'a skipped check is named')
    eq(o['leftover'], 'phone keeps the build', 'leftover read')
    check(outcome.needs_person(o), 'a skipped check asks the person')
    eq(outcome.parse('x', result='not possible')['result'], 'not possible', '--result wins')
    check(not outcome.needs_person(outcome.parse('result: fixed')), 'fixed asks nothing')


def test_items():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        from agent_runner import option_tasks as ot
        old = ot._dir
        ot._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            eq(outcome.on_done(c, 'B9', 'B9 done\nresult: fixed'), '', 'a fixed task says nothing')
            said = outcome.on_done(c, 'B523', 'B523 no way found, keep Choose\nresult: not possible')
            has(said, 'outcome-B523', 'done names the item')
            rows = outcome.asks(c)
            eq([r[1] for r in rows], ['outcome-B523'], 'only the not-possible task is under Needs you')
            eq(rows[0][0], 'OUTCOME', 'its label')
            d = outcome.detail(c, 'B523')
            has(d, 'no way found', 'the journal excerpt')
            has(d, 'Asked: Choose button', 'what the task asked')
            r = json.loads(c.notes('outcome', 'B523.json').read_text())
            opts = option_tasks.stored(r['question'])
            eq(sorted(opts), sorted(outcome.ANSWERS), 'the three options are stored')
            q = opts["Queue the journal's next idea"]
            has(q[0][1], 'share sheet', "the queue-able option carries the journal's next idea")
            has(q[0][1], 'files: app.py', 'and the task\'s files')
            outcome.close('outcome-B523', c)
            eq(outcome.asks(c), [], 'accept as is closes it')
        finally:
            ot._dir = old


def test_keep_without_state():
    """B920: `done` runs with state.C unset; storing the options must not crash."""
    from agent_runner import state
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        old, state.C = state.C, None
        try:
            outcome.on_done(c, 'B523', 'B523 no way\nresult: not possible')
            r = json.loads(c.notes('outcome', 'B523.json').read_text())
            root = c.notes('option-tasks', 'x').parent
            eq(len(option_tasks.stored(r['question'], root=root)), 3, 'options stored under c notes')
            outcome.close('outcome-B523', c)
            eq(option_tasks.stored(r['question'], root=root), {}, 'close drops them')
        finally:
            state.C = old


if __name__ == '__main__':
    sys.exit(report([test_parse, test_items, test_keep_without_state]))
