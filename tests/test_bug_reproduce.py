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
    F = outcome.from_flags
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        said = outcome.on_done(c, 'B860', 'B860 fade the eyes too', F('fixed', reproduced='no', next='try it on the phone'))
        has(said, 'lists under Needs you', 'a B task with --reproduced no and something left goes to Needs you')
        has(str(outcome.card(c, 'B860')), 'never reproduced',
            'the item says the bug was never reproduced')
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        eq(outcome.on_done(c, 'B860', 'B860 fade', F('fixed', reproduced='no')), '', 'F720: nothing left: Landed only')
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        eq(outcome.on_done(c, 'B860', 'B860 fade', F('fixed', reproduced='yes')), '', '--reproduced yes ticks done')


def test_journal_line():
    """F674: the journal's and message's words are no longer read; only --reproduced counts."""
    F = outcome.from_flags
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t), '# B860\nI did not reproduce the eyes showing with the old code.\nNo before/after shot pair.\n')
        eq(outcome.on_done(c, 'B860', 'B860 fade\nreproduced: no', F('fixed')), '', 'no text match any more')


def test_still_broken_reopens():
    """F776: a device bug ends under Needs you; the person's 'still broken' brings it back as a task with their note."""
    F = outcome.from_flags
    got = []
    outcome._plan_add = lambda argv: got.append(argv) or 'B861'
    try:
        with tempfile.TemporaryDirectory() as t:
            c = Conf(Path(t))
            said = outcome.on_done(c, 'B860', 'B860 fade', F('fixed', reproduced='no', skipped=['fade on the iPhone'],
                                                              by=['device'], next='try it on the phone'))
            has(said, 'Needs you', 'a device bug not reproduced stays under Needs you')
            check(outcome.STILL_BROKEN in outcome.buttons('B860', outcome._read(c, 'B860')), 'it offers Still broken')
            out = outcome.close(outcome.item_id('B860'), c, 'still broken: the eyes show on my phone')
            has(out, 'back as B861', 'the reply reopens it')
            has(got[0][1], 'Still broken after B860', 'the new task names the old one')
            has(got[0][1], 'the eyes show on my phone', 'with the note')
    finally:
        outcome._plan_add = None


def test_brief_text():
    has(brief.BUG_PROMPT, 'reproduce first', 'the B brief says reproduce first')
    has(brief.BUG_PROMPT, '--reproduced no', 'and names the flag')
    has(brief.BUG_PROMPT, 'never ask the person which build', "F833: can't-reproduce never asks which build")
    check('DECIDE: Couldn' not in brief.BUG_PROMPT, 'F833: no DECIDE on a bug the agent cannot reproduce')
    check(brief.bug_task('B860') and not brief.bug_task('F5'), 'only B tasks get it')
    check(not hasattr(outcome, 'not_reproduced'), 'the text match is gone')


if __name__ == '__main__':
    sys.exit(report([test_flag_goes_to_needs_you, test_journal_line, test_still_broken_reopens, test_brief_text]))
