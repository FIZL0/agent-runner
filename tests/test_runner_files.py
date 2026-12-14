#!/usr/bin/env python3
"""B1007: the runner's own notes files (.runner/) never hold a land, and `done` never commits them.

    python3 tests/test_runner_files.py        (no network; a second of git)
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from _check import eq, git, report

from agent_runner import state as m_state  # noqa: E402
from agent_runner import land as L, runner_files as RF  # noqa: E402
from agent_runner import join as J  # noqa: E402


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'proj'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n- [ ] **D4** docs | files: d.md\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')  # no .gitignore: nothing keeps .runner/ out of git
    git(repo, 'checkout', '-q', '-b', 'task/D4')
    (repo / 'd.md').write_text('docs\n', encoding='utf-8')
    (repo / '.runner').mkdir(exist_ok=True)
    (repo / '.runner/fetched-claims').write_text('the slot\'s copy\n', encoding='utf-8')
    git(repo, 'add', '-f', 'd.md', '.runner/fetched-claims')
    git(repo, 'commit', '-qm', 'D4: docs, and the runner file by mistake')
    git(repo, 'checkout', '-q', 'main')
    (repo / '.runner').mkdir(exist_ok=True)
    (repo / '.runner/fetched-claims').write_text('the live copy\n', encoding='utf-8')
    return repo


def test_land(repo: Path):
    print('land: a branch carrying .runner/fetched-claims lands; the live untracked copy stays')
    r = subprocess.run(['git', 'merge', '--no-ff', '-q', 'task/D4'], cwd=repo, capture_output=True, text=True)
    eq(r.returncode != 0 and 'untracked' in r.stderr, True, 'plain git refuses the merge (the bug: read as edits)')
    m_state.init(repo)
    alarms = []
    L.alarm = lambda *a, **k: alarms.append(a)
    J.LAND_WAIT = 2
    L.LAND_WAIT = 2
    merged = git(repo, 'rev-parse', 'task/D4')
    eq(L.land('D4', 'main', merged), None, 'it landed')
    eq((repo / 'd.md').exists(), True, 'with the work')
    eq((repo / '.runner/fetched-claims').read_text(encoding='utf-8'), 'the live copy\n', 'live copy kept')
    eq(git(repo, 'ls-files', '.runner'), '', 'the runner file is not tracked on main')
    eq(alarms, [], 'no alarm about edits')
    eq(RF.named(repo, 'task/D4', ['.runner/fetched-claims', 'a.py'], '.runner/'),
       '; .runner/fetched-claims (the runner\'s own file, committed by D4)', 'a STOPPED line names the file and task')
    eq(subprocess.run(['git', 'check-ignore', '-q', '.runner/x'], cwd=repo).returncode, 0, '.runner/ is now ignored')


def test_done_drop(tmp: Path):
    print('done: a staged .runner/ file is left out of the commit')
    import os
    from unittest import mock
    from _check import run
    sys.path.insert(0, str(Path(__file__).parent))
    import test_runner as TR
    with mock.patch.dict(os.environ, {'AGENT_RUNNER_HOME': str(tmp / 'home')}):
        (tmp / 'done').mkdir()
        repo = TR.make_repo(tmp / 'done')
        TR.m_state.init(repo)
        todo = repo / 'plan/TODO.md'
        todo.write_text(todo.read_text().replace('### Stretch', '- [ ] **G7** code | files: g7.py\n\n### Stretch'))
        git(repo, 'commit', '-qam', 'plan: G7')
        d = TR.task_branch(repo, 1, 'G7')
        (d / 'g7.py').write_text('# g7\n', encoding='utf-8')
        (d / '.runner').mkdir(exist_ok=True)
        (d / '.runner/fetched-claims').write_text('x\n', encoding='utf-8')
        git(d, 'add', '-f', '.runner/fetched-claims')
        eq(RF.staged(d, '.runner/'), ['.runner/fetched-claims'], 'staged before done')
        r = run(d, 'done', 'G7', 'G7: code')
        eq(r.returncode, 0, 'done passed: ' + r.stdout[-300:] + r.stderr[-300:])
        files = git(d, 'show', '--name-only', '--format=', 'HEAD').split()
        eq(('g7.py' in files, '.runner/fetched-claims' in files), (True, False), 'the work in, the runner file out')
    eq(RF.notes_prefix(type('C', (), {'run': {'notes': '.runner'}})()), '.runner/', 'notes prefix')


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        test_land(make_repo(tmp))
        test_done_drop(tmp)
    return report([])


if __name__ == '__main__':
    sys.exit(main())
