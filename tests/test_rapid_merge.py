#!/usr/bin/env python3
"""F906: in rapid mode a merge runs no test gate (merge_test = false), like Paseo; other modes keep it.

    python3 tests/test_rapid_merge.py        (temp repos, no agent; a second)
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from _check import eq, git, report

from agent_runner import config as CF  # noqa: E402
from agent_runner import merge_run as MR  # noqa: E402


def repo_with(tmp: Path, text: str) -> CF.Config:
    repo = tmp / 'proj'
    (repo / 'plan').mkdir(parents=True, exist_ok=True)
    if not (repo / '.git').exists():
        git(repo, 'init', '-q')
        (repo / '.gitignore').write_text('.runner/\nrunner.local.toml\n')
        (repo / 'plan' / 'TODO.md').write_text('# TODO\n\n### Next\n- [ ] **F1** It | files: a.py\n', encoding='utf-8')
        (repo / 'plan' / 'DONE.md').write_text('# DONE\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'start')
    (repo / 'runner.local.toml').write_text(text, encoding='utf-8')
    return CF.Config(repo)


def test_modes() -> None:
    print('test_modes')
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        eq(repo_with(tmp, '[run]\nmode = "rapid"\ntest = "make test"\n').run['merge_test'], False, 'rapid: no merge gate')
        eq(repo_with(tmp, '[run]\ntest = "make test"\n').run['merge_test'], True, 'normal keeps the merge gate')
        eq(repo_with(tmp, '[run]\nmode = "careful"\n').run['merge_test'], True, 'careful keeps it')
        eq(repo_with(tmp, '[run]\nmode = "rapid"\nmerge_test = true\n').run['merge_test'], True, 'set by hand wins')


def test_queue_cmd() -> None:
    print('test_queue_cmd')
    said: list[str] = []
    done = subprocess.CompletedProcess([], 0, 'a.py\n', '')

    def fake(cfg: dict) -> SimpleNamespace:
        return SimpleNamespace(repo=Path('.'), branch='main', ref=lambda t: 'task/' + t, settings=lambda: cfg,
                               log=said.append)
    with mock.patch.object(MR, '_git', return_value=done), mock.patch.object(MR, 'release_entry', return_value=False):
        eq(MR.QueueRun._cmd(fake({'merge_test': False, 'test': 'make test'}), 'F1', Path('.')), 'true',
           'merge_test off: the gate command passes at once')
        eq(any('merge_test is off' in s for s in said), True, 'and the run log says so', )


if __name__ == '__main__':
    raise SystemExit(report([test_modes, test_queue_cmd]))
