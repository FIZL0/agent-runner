"""F450: a chat's task card: the tasks a chat is about or queued (/live's `about`), each a row that opens it in the
Plan queue, with a − that makes the card one line.

    python3 tests/test_web_chats_task.py
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _check import check, eq, report
from _web import fake_repo, in_tmp, logic_js

from agent_runner import control_settled as CS  # noqa: E402
from agent_runner import session_now as N  # noqa: E402
from agent_runner import state as S  # noqa: E402

RUN = Path(__file__).resolve().parents[1] / 'run'
ROWS = [{'id': 'F1', 'title': 'Board page for the run', 'state': 'open'},
        {'id': 'B2', 'title': 'Fix <the> merge', 'state': 'blocked'},
        {'id': 'F3', 'title': 'Third', 'state': 'open'}, {'id': 'F4', 'title': 'Fourth', 'state': 'open'}]


def test_rows() -> None:
    out = logic_js([['chatTaskRows', ['B2', 'X9', 'F1', 'B2'], ROWS], ['chatTaskRows', [], ROWS],
                    ['chatTaskRows', ['F4', 'F3', 'B2', 'F1'], ROWS], ['chatTaskRows', None, None]])
    eq([q['id'] for q in out[0]], ['B2', 'F1'], 'the open tasks it names, in its order, each once; a gone one drops out')
    eq(out[1], [], 'none for a chat about nothing')
    eq(len(out[2]), 4, 'every open one it names')
    eq(out[3], [], 'nothing read, nothing drawn')


def test_held_stays_b927() -> None:
    rows = [{'id': 'F576', 'title': 'a', 'state': 'running s1'}, {'id': 'F577', 'title': 'b', 'state': 'after'},
            {'id': 'R25', 'title': 'Audit', 'state': 'held', 'held': True},
            {'id': 'R26', 'title': 'Review', 'state': 'after', 'after': ['R25'], 'after_title': 'R25 (held)'}]
    out, = logic_js([['chatTaskRows', ['F576', 'F577', 'R25', 'R26', 'B926'], rows]])
    eq([q['id'] for q in out], ['F576', 'F577', 'R25', 'R26'], 'a held task and the one after it stay on the card')
    html, = logic_js([['chatTaskHTML', 'c3', out, False, [], []]])
    check("Held: a run won" in html and 'Waits for R25 (held)' in html, 'they say Held and Waits for R25 (held)', html)
    from agent_runner import ui_model as U
    eq(U.after_words(['R25'], {'R25': 'Audit'}, {'R25'}, held={'R25'}), 'R25 (held)', 'a held task it waits on says so')


def test_html() -> None:
    whole, line, none = logic_js([['chatTaskHTML', 'c3', ROWS[:2], False, [], []],
                                  ['chatTaskHTML', 'c3', ROWS[:2], True, [], []],
                                  ['chatTaskHTML', 'c3', [], False, [], []]])
    check('data-taskgo="F1"' in whole and 'data-taskgo="B2"' in whole, 'each row opens its task in the Plan queue', whole)
    eq(whole.count('data-tmin="c3"'), 2, 'one − on the card, in its header (the bar and its button)')
    check(whole.index('class="row pbar') < whole.index('data-taskgo'), 'the header comes before the first task row', whole)
    check('<b>Tasks</b></span><span class="small">2</span>' in whole, "the header says 'Tasks' and the count", whole)
    check('aria-expanded="true"' in whole and 'aria-label="Minimize tasks"' in whole and 'Fix &lt;the&gt; merge' in whole,
          'named, and the title escaped', whole)
    check('Waits for you' in whole, "a row says the task's Plan words", whole)
    check('tcard tmin' in line and 'data-tshow="c3"' in line and 'aria-expanded="false"' in line, 'minimized: the header', line)
    check('data-taskgo' not in line and '>2<' in line, 'the whole card minimizes to its header with the count', line)
    eq(none, '', 'no tasks, no card')


def test_auto_min() -> None:
    out = logic_js([['chatTaskMinNow', False, False, 1000, 1500], ['chatTaskMinNow', False, False, 1000, 6000],
                    ['chatTaskMinNow', False, True, 1000, 6000], ['chatTaskMinNow', True, True, 1000, 1001],
                    ['chatTaskMinNow', False, False, 0, 6000]])
    eq(out, [False, True, False, True, False],
       'open at first, minimized by itself a few seconds on, kept open once opened, minimized by hand stays so')


def test_toggle() -> None:
    page = (Path(__file__).resolve().parents[1] / 'agent_runner' / 'page' / '090-chats.js').read_text(encoding='utf-8')
    check("closest('[data-tmin],[data-tshow]')" in page and 'else TOPEN.add(n)' in page,
          'a tap on the header minimizes or shows the card, and showing it keeps it open')


@in_tmp
def test_queued(tmp: Path) -> None:
    repo = fake_repo(tmp)
    S.C.notes('control3.pid').write_text('123 sid-3', encoding='utf-8')
    env = {**os.environ, 'AGENT_RUNNER_REPO': str(repo), 'AGENT_RUNNER_CONTROL': '3', 'AGENT_RUNNER_SLOT': '',
           'AGENT_RUNNER_BY': ''}
    r = subprocess.run([sys.executable, str(RUN), 'plan', 'add', 'F', 'A new page for tasks', '--files', 'x.py'],
                       cwd=repo, env=env, capture_output=True, text=True)
    eq(r.returncode, 0, 'plan add in a chat: ' + r.stderr[-400:])
    tid = r.stdout.split('added ', 1)[1].split()[0] if 'added ' in r.stdout else ''
    with mock.patch.object(CS, 'facts', lambda sid: {'title': '', 'opened': 'B2'}), \
            mock.patch.object(CS, '_title', lambda n, f: 'F1 · board'), mock.patch.object(CS, '_label', lambda: ''):
        eq(CS.chat_tasks(S.C, 3, 'sid-3'), ['F1', 'B2', tid], 'its title, what it was opened from, then what it queued')
        eq(CS.chat_tasks(S.C, 4, 'sid-4'), ['F1', 'B2'], "another chat's queued tasks are not its")
        with mock.patch.object(N.U.S, 'C', S.C):
            eq(N.chat_about('c3', 'sid-3'), ['F1', 'B2', tid], "/live's about")
            eq(N.chat_about('s2', 'sid-3'), [], 'a slot has no task card')
    eq(CS.filed_ids(S.C, 'sid-3'), [], 'queuing a task does not make the chat told about it')
    with mock.patch.object(CS, 'facts', lambda sid: 1 / 0):
        eq(CS.chat_tasks(S.C, 3, 'sid-3'), [], 'what cannot be read gives no card, never an error')


def test_page() -> None:
    page = (Path(__file__).resolve().parents[1] / 'agent_runner' / 'page' / '090-chats.js').read_text(encoding='utf-8')
    check("chatTaskCard(n):'')+questionCard(n)" in page, 'the card stands over the question card in the dock')




def test_one_motion_f593() -> None:
    d = Path(__file__).resolve().parents[1] / 'agent_runner' / 'page'
    chats, q, dismiss, css = ((d / f).read_text(encoding='utf-8') for f in
                              ('090-chats.js', '095-question.js', '096-dismiss.js', '050-chats.css'))
    card = chats[chats.index('function chatTaskCard'):chats.index('const taskWhen')]
    check(card.count('dockDraw()') == 3 and 'render();' not in card, 'task card: auto-minimize, minimize, grow and hide draw through dockDraw')
    check('.animate(' not in card and '.animate(' not in q, 'no popup animates on its own')
    check('return dockMove(still)' in q, 'the question card moves through the same dockMove')
    for f in ('function questionDismiss', 'function questionGrowSoon'):
        body = q[q.index(f):q.index('\n}\n', q.index(f))]
        check('questionDraw()' in body, f'{f} draws through questionDraw (dockMove)')
    mini = dismiss[dismiss.index('function questionMinimize'):dismiss.index('\n}\n', dismiss.index('function questionMinimize'))]
    check('questionDraw()' in mini, 'question minimize and grow draw through questionDraw (dockMove)')
    m = q[q.index('function dockMove'):]
    check('.qcard' in q and '.tcard' in q and 'moAnim(' in m and 'feedGlide(was)' in m, 'dockMove fades a new card, glides moved ones and the frame')
    check("translate:`0 ${d}px`" in m, 'a card under one that changed height glides from where it was')
    check(not any('transition' in r and 'height' in r for r in css.splitlines() if '.tcard' in r or '.qcard' in r), 'no CSS height transition of its own')


if __name__ == '__main__':
    raise SystemExit(report([test_rows, test_held_stays_b927, test_html, test_auto_min, test_toggle, test_queued, test_page, test_one_motion_f593]))
