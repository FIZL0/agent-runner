#!/usr/bin/env python3
"""B1162: a merge held by edits in the main checkout: the runner's own plan marks are committed, not held on; a
person's edits still hold, as one Needs you item for every merge they hold."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _check import check, eq, report  # noqa: E402

from agent_runner import edits_held as EH  # noqa: E402

TODO = '# Tasks\n\n- [ ] **R55** check merge health\n- [ ] **F1** a feature\n'


def _repo(d: Path):
    def git(*a):
        return subprocess.run(['git', '-C', str(d), *a], capture_output=True, text=True)
    git('init', '-q', '-b', 'main')
    git('config', 'user.email', 't@t')
    git('config', 'user.name', 't')
    (d / 'plan').mkdir()
    (d / 'plan' / 'TODO.md').write_text(TODO)
    git('add', '-A')
    git('commit', '-qm', 'init')
    return git, SimpleNamespace(root=d, plan_dir=d / 'plan')


def test_blocked_mark_committed():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        git, c = _repo(d)
        (d / 'plan' / 'TODO.md').write_text(TODO.replace('check merge health',
                                                          'check merge health — BLOCKED: merge health is red'))
        check(EH.commit_runner_lines(git, c), 'a dirty TODO.md holding only a BLOCKED mark is committed')
        eq(git('status', '--porcelain').stdout.strip(), '', 'nothing is left to hold the merge')


def test_person_edits_hold():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        git, c = _repo(d)
        (d / 'plan' / 'TODO.md').write_text(TODO + '\nSome notes of my own.\n')
        check(not EH.commit_runner_lines(git, c), 'a person\'s prose in the plan still holds')
        (d / 'plan' / 'TODO.md').write_text(TODO)
        (d / 'x.py').write_text('x')
        git('add', 'x.py')
        git('commit', '-qm', 'x')
        (d / 'x.py').write_text('y')
        check(not EH.commit_runner_lines(git, c), 'edits outside the plan still hold')


def test_one_item_for_one_hold():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        ask = lambda tid, c=None: d / f'{tid}.json'  # noqa: E731
        with mock.patch('agent_runner.asks.ask_file', ask), mock.patch.object(EH.S, 'alarm', lambda *a: None), \
                mock.patch.object(EH.S, 'edited', lambda: {'src/a.py'}):
            EH._ASKED.clear()
            for tid in ('B1', 'B2', 'B3'):
                EH.held(tid, 'uncommitted edits', 0, now=10 ** 6)
            rows = EH.cards()
            eq(len(rows), 1, 'three merges held by the same edits make one Needs you item')
            eq(rows[0]['held'], ['B1', 'B2', 'B3'], 'it names every held task')
            json.loads((d / 'B2.json').read_text())


if __name__ == '__main__':
    sys.exit(report([test_blocked_mark_committed, test_person_edits_hold, test_one_item_for_one_hold]))
