#!/usr/bin/env python3
"""B999a: `done` never commits a plan that lost another task: a top-level task in HEAD's TODO.md that the staged
plan has in neither TODO.md nor DONE.md is put back from HEAD."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest import mock

from _check import eq, check, has, report


def test_stale_todo_keeps_other_task():
    print('B999a: done with a stale TODO.md missing another task keeps that task')
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        with mock.patch.dict(os.environ, {'AGENT_RUNNER_HOME': str(tmp / 'home')}):
            stale_run(tmp)


def stale_run(tmp: Path):
    import test_runner as TR
    from _check import git, run
    R = TR.m_state
    repo = TR.make_repo(tmp)
    R.init(repo)
    todo = repo / 'plan/TODO.md'
    todo.write_text(todo.read_text().replace(
        '### Stretch', '- [ ] **G2** code | files: g2.py\n- [ ] **V6** a release\n  - sub line\n\n### Stretch'))
    git(repo, 'commit', '-qam', 'plan: G2, V6')
    d = TR.task_branch(repo, 1, 'G2')
    (d / 'g2.py').write_text('# g2\n', encoding='utf-8')
    wt = d / 'plan/TODO.md'
    wt.write_text(wt.read_text().replace('- [ ] **V6** a release\n  - sub line\n', ''))  # a stale read of the plan
    r = run(d, 'done', 'G2', 'G2: code', '--no-test')
    check(r.returncode == 0, 'done ends well', r.stdout + r.stderr)
    has(r.stdout, r'V6', 'the kept task is named')
    head = git(d, 'show', 'HEAD:plan/TODO.md')
    check('**V6** a release\n  - sub line' in head, 'V6 and its lines are still in the committed TODO.md', head)
    check('**G2**' not in head, 'G2 itself left TODO.md (its tick)', head)
    check('**G2**' in git(d, 'show', 'HEAD:plan/DONE.md'), 'G2 is in DONE.md')
    git(d, 'checkout', '-q', '--detach')


def test_keep_plan_unit():
    print('B999a: plan_keep puts back only lost top-level ids, in place')
    from agent_runner.done import kept_back
    head = '# T\n\n### A\n\n- [ ] **X1** one\n  - sub\n- [ ] **X2** two\n- [ ] **X3** three\n'
    now = '# T\n\n### A\n\n- [ ] **X3** three\n'
    text, ids = kept_back(head, now, '- [x] **X2** two\n', 'X9')
    eq(ids, ['X1'], 'X2 is in DONE.md, so only X1 comes back')
    eq(text, '# T\n\n### A\n\n- [ ] **X1** one\n  - sub\n- [ ] **X3** three\n', 'put back before X3, with its sub line')
    eq(kept_back(head, now, '', 'X1')[1], ['X2'], "the task's own id is never put back")


if __name__ == '__main__':
    raise SystemExit(report([test_keep_plan_unit, test_stale_todo_keeps_other_task]))
