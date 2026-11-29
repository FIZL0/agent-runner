"""B893: the Decide pill opens the card on a tap and it stays open while the reader scrolls; the card's room changing
keeps the message in view where it was.

    python3 tests/test_web_question_pin.py
"""
from __future__ import annotations

from pathlib import Path

from _check import check, eq, report
from _web import in_tmp

import test_web_question_scroll as Q
from agent_runner import web as W



def test_pill_opens(tmp: Path) -> None:
    out = Q.run(tmp, """
      live(ASK); scroll(400); say(hid(), look()); show(); say(hid(), look());
      scroll(600); await pass(3000); say(hid(), look()); mini(); scroll(800); say(hid(), look());""")
    if not out:
        return
    eq(out[0], [True, 'min'], 'scrolled up, the card is the pill')
    eq(out[1], [False, 'card'], 'a tap on the pill opens the whole card, shown')
    eq(out[2], [False, 'card'], 'it stays open while the reader scrolls on')
    eq(out[3], [True, 'min'], 'minimized again, the scroll shrinks it as before')


def test_keeps_place(tmp: Path) -> None:
    js = (W.PAGE_DIR / '095-question.js').read_text(encoding='utf-8')
    check('function questionKeepPlace(set)' in js and 'el.scrollTop+=d' in js, 'the message in view stays in place as the room changes')
    out = Q.run(tmp, """
      let y = 100; const msg = {isConnected: true, getBoundingClientRect: () => ({top: y, bottom: y + 50})};
      const past = {scrollTop: 500, getBoundingClientRect: () => ({top: 80}), querySelectorAll: () => [msg]};
      up = 400; globalThis.$ = k => past;
      questionKeepPlace(() => { y = 70 }); say(past.scrollTop);
      questionKeepPlace(() => { y = 130 }); say(past.scrollTop);""")
    eq(out, [[470], [530]], 'the room going or coming back moves the history so the message in view stays put')
    check('QN.mv=null;questionKeepPlace(set);a.cancel()' in js, 'the room goes after the slide and fade, anchored')
    check('if(!on){questionKeepPlace(set);' in js, 'and comes back anchored')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(f) for f in (test_pill_opens, test_keeps_place)]))
