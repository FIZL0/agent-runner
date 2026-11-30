"""B900: a terminal chat at its usage limit shows a line saying when it resumes in place of the reply box
(agent_runner/page/151-chatlimit.logic.js, 150-shared.js).

    python3 tests/test_chat_limit.py        (needs node)
"""
from __future__ import annotations

import shutil

from _check import check, eq, report

from _web import logic_js

LIMIT = '> fix the bug\n\n  ⎿  Usage limit reached · Continuing automatically at 4am\n\n> \n'
NORMAL = '> fix the bug\n\n● Done: the test passes.\n\n> \n'


def test_limit_hides_box():
    if not shutil.which('node'):
        print('  (node missing: skipped)')
        return
    r = logic_js([['chatLimitDock', LIMIT, '<div class="row"></div><form class="box">\n<textarea></textarea></form>'],
                  ['chatLimitDock', NORMAL, '<div class="row"></div><form class="box">\n<textarea></textarea></form>'],
                  ['chatLimitDock', '', '<div class="row"></div><form class="box">\n<textarea></textarea></form>'],
                  ['chatLimit', 'Usage limit reached'],
                  ['chatLimit', "You've hit your session limit reached · resets 3pm (Europe/Paris)"],
                  ['chatLimitDock', LIMIT + '> go on\n\n● Going on with the fix.\n\n> \n', '<div class="row"></div><form class="box">\n<textarea></textarea></form>']])
    eq(r[5], '<div class="row"></div><form class="box">\n<textarea></textarea></form>', 'the limit cleared (the agent wrote after it): the box is back')
    check('class="box"' not in r[0] and 'resumes at 4am' in r[0], 'a usage-limit screen: no box, the line says 4am', r[0])
    eq(r[1], '<div class="row"></div><form class="box">\n<textarea></textarea></form>', 'a normal screen keeps the box')
    eq(r[2], '<div class="row"></div><form class="box">\n<textarea></textarea></form>', 'no screen read yet keeps the box')
    eq(r[3], {'line': 'Usage limit reached: it resumes by itself later'}, 'no time given: a line all the same')
    check(r[4] and '3pm' in r[4]['line'], 'a reset time is read too', r[4])


if __name__ == '__main__':
    raise SystemExit(report([test_limit_hides_box]))
