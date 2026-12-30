#!/usr/bin/env python3
"""B1012: the toast: at the top in the run app's own look, at most two lines, and an answer's toast in plain words.

    python3 tests/test_answer_toast.py        (a temp repo, no agent, no network)
"""
from __future__ import annotations
import re
from pathlib import Path
from _check import check, eq, report
from agent_runner import ui_model as U  # noqa: E402
from _ui_model import in_tmp, fake_run  # noqa: E402

PAGE = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'
LONG = ('Queue F665 Rapid/careful/production mode: a project setting that picks how careful a run is, with its '
        'checks, its reviews and its release gate, and F666 Behaviour tab: the Settings page gets a tab of its own')


def test_toast_look(tmp: Path) -> None:
    css = (PAGE / '060-shared.css').read_text(encoding='utf-8')
    rule = re.search(r'\.toast\{[^}]*\}', css)[0]
    check('top:' in rule and 'bottom:' not in rule, 'the toast sits at the top, not the bottom', rule)
    check('safe-area-inset-top' in rule, 'under the top bar, safe-area aware', rule)
    check('var(--surface)' in rule and 'color:var(--fg)' in rule, "a card on the app's surface, --fg text", rule)
    check('-webkit-line-clamp:2' in rule, 'at most two lines, cut with an ellipsis', rule)
    check(re.search(r'\.toast\.bad\{[^}]*--bad', css), 'a failure has the --bad edge', css)
    anim = (PAGE / '150-shared.css').read_text(encoding='utf-8')
    check(re.search(r'\.toast:not\(\[hidden\]\)\{animation:toastdown var\(--dur\)', anim), 'it slides down on --dur', anim)


def test_answer_said(tmp: Path) -> None:
    repo = fake_run(tmp)
    todo = repo / 'plan' / 'TODO.md'
    real = U.RUN[0]

    def queue(argv):  # the confirm queues two tasks, as a DECIDE's answer can
        # T274: no real `./run` child process: under the gate's load it raced the other suites; the toast's words
        # depend only on the plan command's argv and the titles it adds, so a fake confirm stands in for it
        check(argv[:2] == ['plan', 'confirm'] and 'D3' in argv, 'the answer runs the plan confirm', argv)
        out = (0, 'D3 answered')
        with todo.open('a', encoding='utf-8') as f:
            f.write('- [ ] **F665** Rapid/careful/production mode: A project setting that picks how careful a run is | files: a.py\n'
                    '- [ ] **F666** Behaviour tab. The Settings page gets a tab of its own | files: b.py\n')
        return out
    U.RUN[0] = queue
    try:
        r = U.answer('D3', LONG)
    finally:
        U.RUN[0] = real
    check(r['ok'], 'the answer ran', r)
    eq(r['said'], 'Queued F665 Rapid/careful/production mode, F666 Behaviour tab', 'the toast names the queued titles')
    eq(U.answer_said(f'D3 answered ({LONG} (with parens)): a run starts it', {}, LONG + ' (with parens)'), 'D3 answered: a run starts it', 'with nothing queued, no task text either')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_toast_look), in_tmp(test_answer_said)]))
