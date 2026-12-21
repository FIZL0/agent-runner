#!/usr/bin/env python3
"""B1190a: `done --blocked WHY --recheck CHECK[,CHECK]` keeps the checks in the ask file; a DECIDE and a bad check
are refused.

    python3 tests/test_done_recheck.py        (no network; a few seconds, mostly git)
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from _check import eq, git, has, report, run

from agent_runner import state as state_m  # noqa: E402


def make(t: Path) -> tuple[Path, dict]:
    root = t / 'proj'
    root.mkdir()
    git(root, 'init', '-q')
    (root / 'runner.toml').write_text('[run]\nremote = false\ntest = "true"\n[run.checks.foo]\ncmd = "true"\n'
                                      '[git]\npush = false\n', encoding='utf-8')
    (root / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    (root / '.runner').mkdir()
    (root / 'plan').mkdir()
    (root / 'plan' / 'TODO.md').write_text('# TODO\n\n### Queue\n\n' + ''.join(
        f'- [ ] **{t}** job {t} | files: {t}.py\n' for t in ('F1', 'F2', 'F3')), encoding='utf-8')
    git(root, 'add', '-A')
    git(root, 'commit', '-qm', 'start')
    state_m.init(root)
    return root, {**os.environ, 'AGENT_RUNNER_REPO': str(root)}


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t).resolve())
        todo = root / 'plan' / 'TODO.md'
        done = lambda tid, why, *more: run(root, 'done', tid, f'{tid}: x', '--blocked', why, *more, env=env)  # noqa: E731
        print('a BLOCKED with --recheck keeps the checks in the ask file')
        r = done('F1', 'BLOCKED: x', '--recheck', 'check:foo')
        eq(r.returncode, 0, 'blocks: ' + (r.stdout + r.stderr)[-300:])
        f = root / '.runner' / 'asks' / 'F1.json'
        eq(json.loads(f.read_text(encoding='utf-8')).get('recheck') if f.is_file() else None, ['check:foo'],
           'recheck in the ask file')
        print('a DECIDE and a bad check are refused')
        before = todo.read_text(encoding='utf-8')
        r = done('F2', 'DECIDE: x or y? [X / Y]', '--recheck', 'check:foo')
        eq(r.returncode, 2, 'DECIDE refused')
        has(r.stderr, 'DECIDE', 'says why')
        r = done('F3', 'BLOCKED: x', '--recheck', 'nope')
        eq(r.returncode, 2, 'bad check refused')
        has(r.stderr, 'no such check', 'says why')
        eq(todo.read_text(encoding='utf-8'), before, 'nothing blocked')
        eq((root / '.runner' / 'asks' / 'F2.json').exists(), False, 'no ask file for the refused DECIDE')
    return report([])


if __name__ == '__main__':
    raise SystemExit(main())
