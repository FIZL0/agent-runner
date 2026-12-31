#!/usr/bin/env python3
"""T319: a rapid-mode merge end to end (F905), in a throwaway repo through the real `merge.merge`: with
`[run] mode = "rapid"` a task lands although its `test` command fails (merges run no tests); the same repo in
normal mode refuses it on that failing gate.

    python3 tests/test_rapid_merge_e2e.py        (no network; some seconds of git)

Only the agent session is left out: the task's branch is made by hand, as a session would leave it.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from _check import eq, git, report

from agent_runner import config as CF  # noqa: E402
from agent_runner import state as state_m
from agent_runner import merge as M  # noqa: E402

CF.FIXED['merge_ahead'] = False


def land(mode: str):
    """A repo whose `test` always fails, in `mode`; returns (merge's result, whether a.py reached main)."""
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / 'proj'
        repo.mkdir()
        git(repo, 'init', '-q', '-b', 'main')
        (repo / 'plan').mkdir()
        todo = repo / 'plan/TODO.md'
        todo.write_text('# TODO\n\n### Next\n\n- [ ] **F1** work | files: a.py\n', encoding='utf-8')
        (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
        (repo / 'runner.toml').write_text(f'[run]\nmode = "{mode}"\ntest = "false"\nmin_free_gb = 0\n'
                                          'remote = false\nfix_merges = false\n', encoding='utf-8')
        (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'start')
        state_m.init(repo)
        eq(state_m.C.run.get('merge_test', True), mode != 'rapid', f'{mode}: merge_test from the preset')

        git(repo, 'checkout', '-q', '-b', 'task/F1')
        (repo / 'a.py').write_text('# a\n', encoding='utf-8')
        todo.write_text(todo.read_text(encoding='utf-8').replace('- [ ] **F1**', '- [x] **F1**'), encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'F1: work')
        git(repo, 'checkout', '-q', 'main')

        r = M.merge('F1', 'main')
        return r, git(repo, 'ls-tree', '--name-only', 'main', 'a.py') == 'a.py'


def main():
    r, landed = land('rapid')
    eq((r, landed), (None, True), 'rapid: F1 lands although its test command fails')
    r, landed = land('normal')
    eq(landed, False, f'normal: the failing gate keeps F1 off main (merge gave {r!r})')


if __name__ == '__main__':
    sys.exit(report([main]))
