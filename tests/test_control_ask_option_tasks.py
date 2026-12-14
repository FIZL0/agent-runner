"""B1008: a control session's DECIDE whose options have stored tasks (an option-tasks file with the same question)
is shown under Needs you at once and filed as an item with both buttons.

    python3 tests/test_control_ask_option_tasks.py
"""
from __future__ import annotations

import json
from contextlib import ExitStack
from pathlib import Path

from _check import check, eq, report  # noqa: F401 (sets the suite's own environment first)
from _ui_model import in_tmp
from test_chat_question import asks, say
from test_chat_question_need import World, home

from agent_runner import chat_question as CQ, need_detail as ND, option_tasks as O, plan as P, state as S

Q = ('opentennis-mods: the only example character (Starter) is Ashley-sized, and MAKE-A-MOD.md never says how to '
     'change its moves. What should be added?')
OPTS = '[Guide and one example per size / Guide only, no new examples]'
ANSWER = f'The README now names opentennis.\n\nDECIDE: {Q} {OPTS}'
NAMES = ['Guide and one example per size', 'Guide only, no new examples']


def world(f):
    def go(tmp: Path) -> None:
        with ExitStack() as env:
            w = World(tmp, env)
            d = S.C.notes(O.DIR, 'x').parent
            d.mkdir(parents=True, exist_ok=True)
            (d / 'starter-sizes.json').write_text(json.dumps({'question': f'{Q} {OPTS}', 'options': {
                NAMES[0]: [['D', 'Guide and one example per size', '--files', 'MAKE-A-MOD.md']],
                NAMES[1]: [['D', 'Guide only', '--files', 'MAKE-A-MOD.md']]}}))
            w.rows[:] = [*asks(ANSWER)]
            f(w)
    go.__name__ = f.__name__
    return in_tmp(go)


def test_card(w: World) -> None:
    a = CQ.ask(w.rows)
    eq(a and [o['name'] for o in a['options']], NAMES, 'the answer ends on the question, both options')
    eq(CQ.tapped(a['question']), False, 'stored option tasks are not a tap')
    eq(CQ.about_concept(a['question']), False, 'about no concept')
    eq([[o['name'] for o in r['options']] for r in home(w)], [NAMES], 'a Needs you row at once, both buttons')


def test_filed(w: World) -> None:
    tid = w.file(ANSWER)
    check(tid and tid in w.waits(), 'filed under Needs you', tid)
    line = next((x[3] for x in P.asks(S.C.todo) if x[1] == tid), '')
    opts, q = ND.decide_options('', line, f'DECIDE: {line}')
    eq([o['name'] if isinstance(o, dict) else o for o in opts], NAMES, f'both buttons: {line}')
    data = json.loads((S.C.notes(O.DIR, 'x').parent / 'starter-sizes.json').read_text())
    eq(data.get('item'), tid, 'B1022: the stored option tasks carry the filed item id')


def test_old_claim(w: World) -> None:
    """The session wrote its file under a name an earlier, tapped question used: that tap's claim is not this one's."""
    import os
    d = S.C.notes(O.DIR, 'x').parent
    claim = d / 'starter-sizes.queued'
    claim.write_text('Old option')
    old = (d / 'starter-sizes.json').stat().st_mtime - 3600
    os.utime(claim, (old, old))
    a = CQ.ask(w.rows)
    eq(CQ.tapped(a['question']), False, 'an older claim is no tap of the new question')
    eq([[o['name'] for o in r['options']] for r in home(w)], [NAMES], 'still a Needs you row, both buttons')
    eq(O.counts(Q), {NAMES[0]: 1, NAMES[1]: 1}, 'its stored tasks count')
    added = []
    eq(len(O.queue(Q, NAMES[1], add=added.append)), 1, 'a tap queues its tasks')
    eq((CQ.tapped(a['question']), O.queue(Q, NAMES[1], add=added.append)), (True, []), 'then it is tapped, once only')


def test_other_wording(w: World) -> None:
    """B1022: the session saved its question and options in other wording than the DECIDE shows: a tap still queues."""
    d = S.C.notes(O.DIR, 'x').parent
    (d / 'starter-sizes.json').write_text(json.dumps({'question': Q.replace('Ashley-sized,', '“Ashley-sized” —').upper(),
                                                      'options': {NAMES[0] + ' (recommended)': [['D', 'Guide']]}}))
    a = CQ.ask(w.rows)
    eq(O.counts(a['question']), {NAMES[0]: 1}, 'counted under the shown option name')
    added = []
    eq(len(O.queue(a['question'], NAMES[0], add=added.append)), 1, 'a tap on the shown option queues its task')


if __name__ == '__main__':
    raise SystemExit(report([world(f) for f in (test_card, test_filed, test_old_claim, test_other_wording)]))
