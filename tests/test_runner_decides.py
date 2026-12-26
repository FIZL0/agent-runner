#!/usr/bin/env python3
"""F840b: Runner decides hands a DECIDE or concept card's choice back to the agent, with its recommended answer.

    python3 tests/test_runner_decides.py        (no agent, no network)
"""
from __future__ import annotations

from _check import check, eq, report
from agent_runner import runner_decides as R
from agent_runner import ui_model
from agent_runner import ui_model_controls as C


def real_reopen() -> None:
    """Through the real run control and answer path, on a fake run: the plan command that reopens the task names its
    recommended option."""
    import tempfile
    from pathlib import Path
    from unittest import mock
    from _ui_model import fake_run
    from agent_runner import ui_model_actions as UA
    with tempfile.TemporaryDirectory() as d:
        repo = fake_run(Path(d))
        todo = repo / 'plan' / 'TODO.md'
        todo.write_text(todo.read_text(encoding='utf-8') + '- [~] **F9** Pick a layout | files: z.py BLOCKED: DECIDE: '
                        'Which layout should the board use? [Small / Full (recommended)]\n', encoding='utf-8')
        ran = []
        with mock.patch.object(UA, 'RUN', [lambda argv: (ran.append(argv), (0, 'ok'))[1]]):
            out = ui_model.run_control('need_runner', tid='F9')
        check(out.get('ok'), 'Runner decides runs on a DECIDE card', out)
        words = ' '.join(' '.join(a) for a in ran)
        check(any('F9' in a for a in ran) and 'Full' in words and 'Runner decides' in words,
              'the task reopens with its recommended answer and the runner-decides note', ran)
        check('Small' not in words, 'not with the other option', ran)


real_reopen()

sent = []
ROWS = {}
ui_model.need_row = lambda tid: ROWS.get(tid, {})
ui_model.answer = lambda tid, text, button=False, note='', keys=None: (
    sent.append((tid, text, button, note)), {'ok': True, 'code': 0, 'out': '', 'argv': []})[1]

ROWS['F1'] = {'id': 'F1', 'label': 'DECIDE', 'answers': [
    {'label': 'Small', 'value': 'Small'}, {'label': 'Full', 'value': 'Full', 'rec': True}]}
out = R.runner_decides('F1')
check(out['ok'], 'it answers')
eq(sent[-1][:3], ('F1', 'Full', True), 'the task reopens with its recommended answer')
check('journal' in sent[-1][3] and 'Runner decides' in sent[-1][3], 'the note asks for the journal and says who decided')

ROWS['F2'] = {'id': 'F2', 'label': 'DECIDE', 'answers': [{'label': 'A', 'value': 'A'}, {'label': 'B', 'value': 'B'}]}
R.runner_decides('F2')
eq(sent[-1][1], R.BEST, 'none marked: the agent is asked for its best pick')

ROWS['F3'] = {'id': 'F3', 'label': 'CONCEPT', 'copy': 'x.html', 'answers': [
    {'label': 'A', 'value': 'A'}, {'label': 'B', 'value': 'B'}]}
ui_model.concept_options = lambda path: [{'name': 'A', 'rec': False}, {'name': 'B', 'rec': True}]
R.runner_decides('F3')
eq(sent[-1][1], 'B', "a concept: its page's recommended option")

ROWS['F4'] = {'id': 'F4', 'label': 'BLOCKED', 'answers': [{'label': 'Done', 'value': 'Done'}]}
n = len(sent)
check(not R.runner_decides('F4')['ok'] and len(sent) == n, 'a BLOCKED is no choice: refused, nothing sent')
check(not R.runner_decides('F9')['ok'], 'a card gone: refused')

c = next(c for c in C.RUN_CONTROLS if c['key'] == 'need_runner')
check(c['fits']({'label': 'DECIDE'}) and c['fits']({'label': 'CONCEPT'}), 'the control fits DECIDE and concept cards')
check(not c['fits']({'label': 'READY'}) and not c['fits']({'label': 'DECIDE', 'picks': {'a': 'b'}}),
      'not a ready- card nor a pick sheet')
check('need_runner' in ui_model.ROW_FNS, 'the control runs its function')

CORNER_DRIVER = r'''
const text = require('fs').readFileSync(process.argv[2], 'utf8');
const cut = (a, b) => text.slice(text.indexOf(a), text.indexOf(b, text.indexOf(a)));
const S = {snap: {controls: [{key: 'need_later'}, {key: 'need_runner'}]}, ob: []};
const I = {clock: '<svg>c</svg>'}, esc = s => String(s), ic = d => `<svg>${d}</svg>`;
eval((cut('const controlOf=', '\n') + cut('const ctlBusy=', '\n') + cut('const NEED_CORNER=', '\n')
  + cut('const RUNNER_ICON=', '\n') + cut('const needCorner=', '\n') + cut('function needCornerHTML', '\n}\n') + '\n}')
  .replace(/^const /gm, 'var '));
console.log(JSON.stringify([needCornerHTML({id: 'F1', acts: ['need_answer1', 'need_later', 'need_runner']}),
                            needCornerHTML({id: 'F2', acts: ['need_answer1']})]));
'''


def corner_icons() -> None:
    import json
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path
    from agent_runner import web as W
    if not shutil.which('node'):
        print('  (no node here: the corner icons check is skipped)')
        return
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'driver.js').write_text(CORNER_DRIVER, encoding='utf-8')
        r = subprocess.run(['node', str(Path(d) / 'driver.js'), str(W.PAGE)], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0, 'node draws the corner icons', r.stderr[-1500:])
    if r.returncode:
        return
    on, off = json.loads(r.stdout)
    check('data-ctl="need_runner"' in on and 'data-ctl="need_later"' in on, 'Later and Runner decides in the corner', on)
    check(on.count('aria-label="') == 3 and on.count('title="') == 2, 'each icon has its aria-label and tooltip', on)
    check('aria-label="Runner decides' in on and 'aria-label="Later' in on, 'the labels say what each does', on)
    check('>Runner decides<' not in on and '>Later<' not in on, 'no words of their own on the card', on)
    eq(off, '', 'a card with neither draws no corner')


corner_icons()

raise SystemExit(report([]))
