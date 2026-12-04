#!/usr/bin/env python3
"""F643: a task's brief says to run checks (with `run shot`) and to plan only checks this machine can run.

    python3 tests/test_brief.py
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from _check import check, git, report, run

from agent_runner import runner as R  # noqa: E402

TEXTS = ('Run the checks, do not skip them', 'shot <url-or-file> --width 390', 'reports sideways overflow',
         'truly lacks (a login, a device, a person)', 'give it a Check the runner can run on this machine')


def test_brief() -> None:
    with tempfile.TemporaryDirectory() as t:
        root = Path(t) / 'proj'
        root.mkdir()
        git(root, 'init', '-q', '-b', 'main')
        (root / 'runner.toml').write_text('[run]\nremote = false\n[git]\npush = false\n', encoding='utf-8')
        (root / '.gitignore').write_text('.runner/\n', encoding='utf-8')
        git(root, 'add', '-A')
        git(root, 'commit', '-qm', 'start')
        env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
        env.pop('AGENT_RUNNER', None)
        check(run(root, 'plan', 'add', 'F', 'add a thing | files: a.py', env=env).returncode == 0, 'added F1')
        R.init(root)
        p = R.prompt_for('F1', 1, 1, root, 'main', 'opus')
        for text in TEXTS:
            check(text in p, f'brief has {text!r}', p)
        check('{runner}' not in p, 'runner filled in', p)
    from agent_runner.guide_control import control_topic
    check('a check the runner can run on this machine' in control_topic('queue'), 'control sessions plan runnable checks')


if __name__ == '__main__':
    raise SystemExit(report([test_brief]))
