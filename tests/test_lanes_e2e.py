#!/usr/bin/env python3
"""T79: a lane task (F732) end to end through the real merge, in a throwaway repo: the run on main holds it, the
run on its lane picks it, `merge.merge` lands it on lane/<name> (main untouched, its task blocked on main's plan
naming the branch), and once that branch merges into main `lanes.settle` ticks it.

    python3 tests/test_lanes_e2e.py        (no network; some seconds of git)

Only the agent session is left out: the task's branch is made by hand, as a session would leave it.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from _check import eq, git, report

from agent_runner import config as CF  # noqa: E402
from agent_runner import state as state_m
from agent_runner import branch_queue as lanes, merge as M, sched  # noqa: E402

CF.FIXED['merge_ahead'] = False


def main():
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / 'proj'
        repo.mkdir()
        git(repo, 'init', '-q', '-b', 'main')
        (repo / 'plan').mkdir()
        todo = repo / 'plan/TODO.md'
        todo.write_text('# TODO\n\n### Next\n\n- [ ] **F1** main work | files: a.py\n'
                        '- [ ] **F2** beta work | files: b.py | lane: beta\n', encoding='utf-8')
        (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
        (repo / 'a.py').write_text('# a\n', encoding='utf-8')
        (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\nfix_merges = false\n',
                                          encoding='utf-8')
        (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'start')
        state_m.init(repo)

        eq(sched.off_lane('main'), {'F2': 'beta'}, 'the run on main holds the lane task')
        eq(sched.off_lane('lane/beta'), {'F1': ''}, 'a run on lane/beta picks it, not the main task')

        base = git(repo, 'rev-parse', 'main')
        git(repo, 'checkout', '-q', '-b', 'task/F2')
        (repo / 'b.py').write_text('# beta\n', encoding='utf-8')
        todo.write_text(todo.read_text(encoding='utf-8').replace('- [ ] **F2**', '- [x] **F2**'), encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'F2: beta work')
        git(repo, 'checkout', '-q', 'main')

        eq(M.merge('F2', 'main'), None, 'the merge lands F2')
        eq(git(repo, 'show', 'lane/beta:b.py'), '# beta', 'its work is on lane/beta')
        eq(git(repo, 'ls-tree', '--name-only', 'main', 'b.py'), '', 'and not on main')
        text = git(repo, 'show', 'main:plan/TODO.md')
        eq(('[~] **F2**' in text, 'landed on branch lane/beta' in text), (True, True),
           'main\'s plan holds F2 blocked, naming the branch')
        eq(git(repo, 'diff', '--name-only', base, 'main', '--', 'a.py', 'b.py'), '', 'main\'s code untouched')

        eq(lanes.settle('main'), [], 'lane/beta not merged yet: nothing ticked')
        git(repo, 'merge', '-q', '--no-edit', 'lane/beta')
        eq(lanes.settle('main') in ([], ['F2']), True, 'merged into main: settle ticks F2 unless the merge did')
        eq('**F2**' in todo.read_text(encoding='utf-8'), False, 'F2 off main\'s open list')
        eq('**F2**' in (repo / 'plan/DONE.md').read_text(encoding='utf-8'), True, 'F2 done on main')


if __name__ == '__main__':
    sys.exit(report([main]))
