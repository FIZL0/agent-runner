#!/usr/bin/env python3
"""F677: a task that changes the interface is marked by a flag (`plan add --ui`, `edit --ui/--no-ui`), never
guessed from the words of its text; a `files:` match on UI_FILES still counts.

    python3 tests/test_plan_ui.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report, run

from agent_runner import plan  # noqa: E402


def test_ui_flag():
    print('plan: F677 add --ui marks a task, edit --ui/--no-ui sets and clears it, words are not guessed')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, 'init', '-q')
        (root / 'plan').mkdir()
        todo = root / 'plan' / 'TODO.md'
        todo.write_text('\n'.join(['# TODO', '', '### Next', '', '- [ ] **F1** a new page layout and button | files: a.py',
                                   '- [ ] **F2** the scheduler | files: web/app.css', '']), encoding='utf-8')
        env = {**os.environ, 'AGENT_RUNNER_REPO': str(root), 'AGENT_RUNNER': '1'}
        check(not plan.ui_task(plan.section(todo, 'F1')[0]), 'interface words alone no longer make a UI task')
        check(plan.ui_task(plan.section(todo, 'F2')[0]), 'a UI_FILES match still does')
        r = run(root, 'plan', 'add', 'F', 'the settings', '--files', 'b.py', '--ui', env=env)
        eq(r.returncode, 0, 'add --ui: ' + r.stderr)
        line = plan.section(todo, 'F3')[0]
        has(line, r'the settings \| files: b\.py \| ui: yes$', 'add --ui writes the mark as a field')
        check(plan.ui_task(line), 'and the marked task is a UI task', line)
        eq(run(root, 'plan', 'edit', 'F3', 'better settings', env=env).returncode, 0, 'edit text')
        check(plan.ui_task(plan.section(todo, 'F3')[0]), 'a text edit keeps the mark', plan.section(todo, 'F3')[0])
        eq(run(root, 'plan', 'edit', 'F3', '--no-ui', env=env).returncode, 0, 'edit --no-ui')
        line = plan.section(todo, 'F3')[0]
        check(not plan.ui_task(line) and 'ui:' not in line, '--no-ui clears it', line)
        eq(run(root, 'plan', 'edit', 'F1', '--ui', env=env).returncode, 0, 'edit --ui')
        line = plan.section(todo, 'F1')[0]
        check(plan.ui_task(line) and line.count('ui: yes') == 1, '--ui sets it once', line)
        run(root, 'plan', 'edit', 'F1', '--ui', env=env)
        eq(plan.section(todo, 'F1')[0].count('ui: yes'), 1, 'and twice is still once')
        eq([t for t, _ in plan.restyle_targets(todo=todo)], ['F1', 'F2'], 'a restyle holds the marked and the file-matched')


if __name__ == '__main__':
    sys.exit(report([test_ui_flag]))
