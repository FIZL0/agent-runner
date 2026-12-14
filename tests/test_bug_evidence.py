"""F784: a bug task's fix is backed by a failing-before check, a by-hand check, or it blocks."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, has, report  # noqa: E402

from agent_runner import bug_evidence as E  # noqa: E402
from agent_runner import plan as P  # noqa: E402


def test_no_evidence_blocks():
    has(E.refusal('B1', 'no', []), "couldn't reproduce", 'no repro, no by-hand check: not ticked, block')
    eq(E.refusal('B1', 'no', ['device']), None, 'a device-reported bug ends in a by-hand check')
    eq(E.refusal('B1', 'no', [], blocked=True), None, 'a block is fine')
    eq(E.refusal('F1', 'no', []), None, 'only bug tasks')


def test_journal_evidence():
    has(E.refusal('B1', 'yes', [], 'Fixed the menu. Tests pass.'), 'no check failing', 'yes needs a fail line')
    eq(E.refusal('B1', 'yes', [], 'The roster test fails on main: 3 != 4.'), None, 'a fail-on-main line counts')
    check(not E.failed_before('reproduced before the fix: tests pass'), 'no failure word: no evidence')
    check(not E.says_obvious('It was not obvious at all.'), '"not obvious" is no why')
    eq(E.refusal('B1', 'yes', [], None), None, 'no journal kept: not checked')
    has(E.refusal('B1', 'yes', [], ''), 'no check failing', 'an empty entry: refused')
    check(not E.failed_before('the old code was wrong'), 'a claim about the old code is no failing check')
    check(not E.says_obvious('This is obvious, trust me'), 'the word alone is no why')
    has(E.refusal('B1', 'obvious', [], 'Changed it.'), 'obvious', 'obvious needs a why')
    eq(E.refusal('B1', 'obvious', [], 'Obvious: the constant was 10, not 100.'), None, 'obvious with a why')


def test_still_broken_links():
    with tempfile.TemporaryDirectory() as t:
        todo, done = Path(t) / 'TODO.md', Path(t) / 'DONE.md'
        todo.write_text('# TODO\n', encoding='utf-8')
        done.write_text('# Done\n- [x] **B12** Match menu top bar keeps a fixed size\n', encoding='utf-8')
        tid = P.add('B', 'Match menu top bar still jumps on iPhone', todo=todo, done=done)
        line = next(l for l in todo.read_text(encoding='utf-8').splitlines() if tid in l)
        has(line, "why B12's check missed it", 'a repeat names the ticked task and asks why its check missed')
        check('B12' not in E.linked('B', 'Something new in settings', done), 'other text is left as is')
        check('B12' not in E.linked('F', 'top bar still jumps menu', done), 'only bug reports')
        done.write_text('# Done\n- [x] **B13** Roster Confirm button. Check: tap Confirm on iPhone | files: a.py\n',
                        encoding='utf-8')
        has(E.linked('B', 'B13 still broken', done), '"tap Confirm on iPhone"', 'the old check is named')


if __name__ == '__main__':
    sys.exit(report([test_no_evidence_blocks, test_journal_evidence, test_still_broken_links]))
