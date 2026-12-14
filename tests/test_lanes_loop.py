#!/usr/bin/env python3
"""F732a: the run loop runs each lane's queue (`loop.lane_pick`, picked with branch lane/<name>) and a lane task's
worktree starts from its lane branch (`slot_prep.lane_base` / `task_checkout`), in a throwaway repo.

    python3 tests/test_lanes_loop.py        (no network; some seconds of git)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from _check import eq, git, report

from agent_runner import config as CF  # noqa: E402
from agent_runner import state as m_state  # noqa: E402
from agent_runner import branch_queue as lanes, loop, slot_prep  # noqa: E402

CF.FIXED['merge_ahead'] = False


def setup(t: str, lines: str) -> Path:
    repo = Path(t) / 'proj'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n' + lines, encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\nfix_merges = false\n',
                                      encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    m_state.init(repo)
    return repo


def test_pick():
    with tempfile.TemporaryDirectory() as t:
        repo = setup(t, '- [ ] **F2** beta work | files: b.py | lane: beta\n')
        eq(loop.pick({}, set(), 'main'), None, 'the main queue has nothing')
        task = loop.lane_pick({}, set(), 'main')
        eq(task and task[0], 'F2', 'the lane queue gives F2')
        eq(lanes.names(repo), ['beta'], 'its lane branch was made')
        eq(loop.lane_pick({}, {'F2'}, 'main'), None, 'a tried task is passed over')
        eq(loop.lane_pick({}, set(), 'lane/beta'), None, 'a run on a lane picks no other lane')


def test_main_first():
    with tempfile.TemporaryDirectory() as t:
        setup(t, '- [ ] **F1** main work | files: a.py\n- [ ] **F2** beta work | files: b.py | lane: beta\n')
        eq(loop.pick({}, set(), 'main')[0], 'F1', 'main picks its own task')


def test_base():
    with tempfile.TemporaryDirectory() as t:
        repo = setup(t, '- [ ] **F1** main work | files: a.py\n- [ ] **F2** beta work | files: b.py | lane: beta\n')
        eq(slot_prep.lane_base('task/F1', 'main'), 'main', 'a main task starts on main')
        eq(slot_prep.lane_base('task/F2', 'main'), 'lane/beta', 'a lane task starts on its lane, made if missing')
        eq(lanes.names(repo), ['beta'], 'lane/beta made')
        eq(slot_prep.lane_base('task/F2', 'asked/F2'), 'asked/F2', 'an asked branch is kept')
        eq(slot_prep.lane_base('task/F2', 'lane/beta'), 'lane/beta', 'a lane base is kept')
        git(repo, 'checkout', '-q', '-b', 'side')
        (repo / 'b.py').write_text('# beta\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'beta')
        git(repo, 'checkout', '-q', 'main')
        git(repo, 'branch', '-f', 'lane/beta', 'side')
        d = Path(t) / 'wt'
        git(repo, 'worktree', 'add', '-q', '--detach', str(d), 'main')
        co = slot_prep.task_checkout(d, 'task/F2', 'main')
        eq(co.returncode, 0, 'the checkout works')
        eq((d / 'b.py').exists(), True, 'the worktree has the lane\'s work')


if __name__ == '__main__':
    sys.exit(report([test_pick, test_main_first, test_base]))
