#!/usr/bin/env python3
"""B1179: a push of the shared branch the remote refuses (a hook, a token without `workflow` scope) while
it has not moved is not reported as "has moved": no merge would ever take anything in, so it never pushes.

    python3 tests/test_shared_push_refused.py        (no network; a bare remote in a temp folder)
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from _check import check, git, has, report

from agent_runner import gitops


def make(tmp: Path) -> tuple[Path, Path]:
    repo, bare = tmp / 'proj', tmp / 'origin.git'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\n', encoding='utf-8')
    (repo / 'a.txt').write_text('a\n')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    git(tmp, 'init', '-q', '--bare', '-b', 'main', str(bare))
    git(repo, 'remote', 'add', 'origin', str(bare))
    git(repo, 'push', '-q', '-u', 'origin', 'main')
    return repo, bare


def test_refused() -> None:
    with tempfile.TemporaryDirectory() as t:
        repo, bare = make(Path(t))
        hook = bare / 'hooks/pre-receive'
        hook.write_text('#!/bin/sh\necho "refusing to allow an OAuth App to update workflow" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        (repo / 'b.txt').write_text('b\n')
        git(repo, 'add', 'b.txt')
        git(repo, 'commit', '-qm', 'ours')
        print('a refused push of the shared branch, the remote not moved')
        out = gitops.push(repo, 'main', shared=True)
        check('has moved' not in out, f'it does not say the remote has moved: {out}')
        has(out, r'refused', 'it says the remote refused it')
        has(out, r'OAuth App', 'with the remote\'s own words')


if __name__ == '__main__':
    sys.exit(report([test_refused]))
