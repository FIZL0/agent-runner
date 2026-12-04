"""F648: a bug (B) task must reproduce its bug first; one that ends not reproduced goes to Needs you, not done."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, has, report  # noqa: E402

from agent_runner import brief, outcome  # noqa: E402


class Conf:
    def __init__(self, d: Path, journal: str = ''):
        self.d = d
        self.todo, self.done = d / 'TODO.md', d / 'DONE.md'
        self.todo.write_text('# TODO\n', encoding='utf-8')
        self.done.write_text('# Done\n- [x] **B860** Eyes show through a faded player\n'
                             '- [x] **F5** A feature\n', encoding='utf-8')
        self.journal = d / 'journal'
        for t in ('b860', 'f5'):
            (self.journal / f'2026-12-02-{t}-x').mkdir(parents=True)
            (self.journal / f'2026-12-02-{t}-x' / 'notes.md').write_text(journal, encoding='utf-8')

    def notes(self, *parts):
        p = self.d / 'notes' / Path(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


def test_flag_goes_to_needs_you():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        said = outcome.on_done(c, 'B860', 'B860 fade the eyes too\nresult: fixed\nreproduced: no')
        has(said, 'lists under Needs you', 'a B task with reproduced: no goes to Needs you')
        has(str(outcome.card(c, 'B860')), 'never reproduced',
            'the item says the bug was never reproduced')
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        eq(outcome.on_done(c, 'B860', 'B860 fade\nresult: fixed\nreproduced: yes'), '', 'reproduced: yes ticks done')


def test_journal_line():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t), '# B860\nI did not reproduce the eyes showing with the old code.\nNo before/after shot pair.\n')
        has(outcome.on_done(c, 'B860', 'B860 fade\nresult: fixed'), 'lists under Needs you',
            'a journal saying not reproduced goes to Needs you')
        eq(outcome.on_done(c, 'F5', 'F5 thing\nresult: fixed'), '', 'only bug tasks are held')
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t), '# B860\nReproduced with a failing test, then fixed.\n')
        eq(outcome.on_done(c, 'B860', 'B860 fade\nresult: fixed'), '', 'a reproduced bug ticks done')


def test_brief_text():
    has(brief.BUG_PROMPT, 'reproduce first', 'the B brief says reproduce first')
    has(brief.BUG_PROMPT, 'reproduced: no', 'and names the flag')
    check(brief.bug_task('B860') and not brief.bug_task('F5'), 'only B tasks get it')
    check(not outcome.not_reproduced('x\nreproduced: now, with a failing test'), 'reproduced: now is not a no')
    check(not outcome.not_reproduced('', 'Cannot reproduce after the fix.'), 'gone after the fix is the proof')


if __name__ == '__main__':
    sys.exit(report([test_flag_goes_to_needs_you, test_journal_line, test_brief_text]))
