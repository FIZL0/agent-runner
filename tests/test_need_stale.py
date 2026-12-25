"""F839: Needs you sheds stale items: an unanswered "couldn't reproduce" question closes after 7 days (a later reply
brings it back), a skipped check alone folds into the one by-hand card, and only the newest upgrade ask stays."""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import need_stale, outcome, outcome_triage  # noqa: E402
from agent_runner import plan as P  # noqa: E402

NOW = dt.datetime(2026, 12, 30, 12, 0)
Q = "Couldn't reproduce the blank list; which build did you use and how did you add it?"


def ask(tid, what, label='DECIDE'):
    return (label, tid, '', what, '', f'task {tid}', False)


def test_no_repro_closes():
    asks = [ask('B1', Q), ask('B2', Q), ask('B3', 'Pick a colour for the button [Red / Blue]')]
    asked = {'B1': '2026-12-20 10:00', 'B2': '2026-12-28 10:00', 'B3': '2026-12-01 10:00'}
    got = need_stale.actions(asks, asked, None, NOW)
    eq(got, [('drop', 'B1', need_stale.CLOSED_WHY)], 'only the 7-day-old no-repro question closes')


def test_reply_reopens():
    with tempfile.TemporaryDirectory() as t:
        todo, done = Path(t) / 'TODO.md', Path(t) / 'DONE.md'
        todo.write_text(f'# TODO\n- [~] **B5** list is blank BLOCKED: DECIDE: {Q} (asked 2026-12-20 10:00)\n',
                        encoding='utf-8')
        done.write_text('# Done\n', encoding='utf-8')
        from agent_runner.plan_drop import drop
        drop('B5', need_stale.CLOSED_WHY, todo=todo, done=done)
        check('B5' not in P.open_ids(P.lines(todo)), 'dropped')
        check(need_stale.closed_unanswered('B5', done), 'known as closed for want of an answer')
        P._answer('B5', 'build 412, added from the share sheet', todo)
        check('B5' in P.open_ids(P.lines(todo)), 'a later reply brings it back')
        check('build 412' in todo.read_text(encoding='utf-8'), 'with the reply noted')


def test_live_wordings():
    """T199: the wordings live Needs you held that F839's first patterns missed."""
    for q in ["Couldn't reproduce YouMod sources showing 0 apps; how exactly were they added? [A / B]",
              "Couldn't reproduce AirBeep's warning; was it a plain Install or an older iFizBox build? [A / B]"]:
        check(need_stale.no_repro_question(q), f'no-repro question: {q[:40]}')
    asks = [ask('T188', 'Update agent-runner to 0.137.0 on omarchy-desktop', 'BLOCKED'),
            ask('T193', 'Upgrade the installed agent-runner to 0.138.0 and restart Runner Home', 'BLOCKED')]
    got = need_stale.actions(asks, {}, '0.136.0', NOW)
    eq([(v, t) for v, t, _ in got], [('drop', 'T188')], 'Upgrade the installed … counts as the newest ask')


def test_upgrade_asks():
    asks = [ask('T188', 'Update agent-runner to 0.137.0 on the desktop', 'BLOCKED'),
            ask('T193', 'Update agent-runner to 0.138.0 on the desktop', 'BLOCKED')]
    got = need_stale.actions(asks, {}, '0.136.0', NOW)
    eq([(v, t) for v, t, _ in got], [('drop', 'T188')], 'the older upgrade ask drops, the newest stays')
    check('T193' in got[0][2], 'named as overtaken by the newest')
    got = need_stale.actions(asks, {}, '0.138.0', NOW)
    eq(sorted((v, t) for v, t, _ in got), [('drop', 'T188'), ('unblock', 'T193')],
       'installed version caught up: they clear themselves')


def test_check_folds_into_hand_card():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **B7** t7\n- [x] **F8** t8\n', encoding='utf-8')
        for tid in ('B7', 'F8'):
            c.notes('outcome', f'{tid}.json').write_text(json.dumps(
                {'result': 'check skipped', 'checks': [f'tap Save on the iPhone after {tid}'], 'asked': tid,
                 'settled': True, 'acted': True}))
        outcome_triage._plan_add, old = (lambda argv: ''), outcome_triage._plan_add
        try:
            eq([r[1] for r in outcome.asks(c)], ['outcome-by-hand'], 'one by-hand card, no card per task')
            eq(len(outcome.by_hand(c)), 2, 'both checks are on it')
        finally:
            outcome_triage._plan_add = old


if __name__ == '__main__':
    sys.exit(report([test_no_repro_closes, test_reply_reopens, test_upgrade_asks, test_check_folds_into_hand_card]))
