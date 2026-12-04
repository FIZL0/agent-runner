"""F534: of several questions, each card is answered on its own: the picked one shows 'Answered: <option>' with Undo while
the others stay open; answering another sends the held one at once; each sent message names its question.

    python3 tests/test_web_question_answer_each.py
"""
from __future__ import annotations

from pathlib import Path

from _check import check, eq, report
from _web import in_tmp

import test_web_question_row as R
from agent_runner import chat_question as CQ


def test_each(tmp: Path) -> None:
    out = R.run(tmp, """
      lives([A, B]); pick(0, 'u7#2');
      say(cards(), dock.includes('Answered: Big'), dock.includes('data-qundo'), dock.includes('data-qpick="0" data-q="u7"'));
      now += 600; undo(); say(cards(), dock.includes('Answered'));
      now += 600; pick(1, 'u7#2'); now += 600; pick(0, 'u7'); await pass(5100);
      say(sent.map(x => x.args.text));""")
    if out is None:
        return
    eq(out[0], [0, False, True, True], 'B956: the picked card leaves (no Answered card), Undo stays, the other is the one card')
    eq(out[1], [2, False], 'Undo opens it again')
    texts = out[2][0]
    eq(len(texts), 2, 'both answers went, one after the other')
    check(sorted(CQ.answer_to(t) for t in texts) == ['Which look?', 'Which size?'], 'each names its question', texts)
    check(CQ.answered_with('Which size?', 'Little') in texts, 'the second pick of a card is the one sent', texts)


def test_row_logic(tmp: Path) -> None:
    out = R.run(tmp, """
      const h = {id: 'u7#2', name: 'Big', of: B};
      say(questionRowAsks([A, B, C], h, a => a.id !== 'u7#2').map(a => a.id), questionRowAsks([A, B], null, a => a.id === 'u7').map(a => a.id));""")
    if out is None:
        return
    eq(out[0], [['u7', 'u7#3'], ['u7']], 'B956: the held question leaves the row')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(f) for f in (test_each, test_row_logic)]))
