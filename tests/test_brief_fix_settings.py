#!/usr/bin/env python3
"""F886: a slot's brief lets the agent fix the project's runner settings itself (the main checkout's
runner.local.toml, runner.toml on its branch) instead of blocking to ask the person.

    python3 tests/test_brief_fix_settings.py        (no network; a few seconds, mostly git)
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from _check import check, git, report, run

from agent_runner import brief as B, state as S  # noqa: E402


def main() -> None:
    with tempfile.TemporaryDirectory() as d:
        t = Path(d).resolve()
        root = t / 'proj'
        root.mkdir()
        git(root, 'init', '-q')
        (root / 'runner.toml').write_text('[run]\nremote = false\n[git]\npush = false\n', encoding='utf-8')
        (root / '.gitignore').write_text('.runner/\nrunner.local.toml\n', encoding='utf-8')
        git(root, 'add', '-A')
        git(root, 'commit', '-qm', 'start')
        env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
        check(run(root, 'plan', 'add', 'F', 'job one | files: a.py', env=env).returncode == 0, 'added')
        S.init(root)
        wt = t / 's1'
        git(root, 'worktree', 'add', '-q', '-b', 'task/F1', str(wt))
        p = B.prompt_for('F1', 1, 1, wt, 'main')
        print('the brief says to fix runner settings, and names the main checkout\'s local file')
        check('Fix runner settings yourself' in p, 'the paragraph is there', p[-3000:])
        check(str(root / 'runner.local.toml') in p, 'the main checkout\'s runner.local.toml by its path')
        check('(but its runner.local.toml, below)' in p, 'the main-checkout rule makes the one exception')
        check('{local_settings}' not in p, 'nothing left unfilled')
        check('Block only for what you truly cannot do' in p, 'blocking is for secrets, logins, physical checks')


if __name__ == '__main__':
    raise SystemExit(report([main]))
