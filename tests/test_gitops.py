#!/usr/bin/env python3
"""B936: a task branch whose remote copy is an earlier, conflicting attempt is pushed with no person.

    python3 tests/test_gitops.py        (temp repos with a local remote, a few seconds; every OS)
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from _check import check, eq, git, report

from agent_runner import config as CF  # noqa: E402
from agent_runner import state as state_m
from agent_runner.gitops import push  # noqa: E402


def commit(d: Path, name: str, text: str) -> None:
    (d / name).write_text(text, encoding='utf-8')
    git(d, 'add', name)
    git(d, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', text)


def test_stale_attempt() -> None:
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        repo, bare, other = tmp / 'repo', tmp / 'repo.git', tmp / 'other'
        repo.mkdir()
        git(tmp, 'init', '-q', '--bare', '-b', 'main', str(bare))
        git(repo, 'init', '-q', '-b', 'main')
        (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
        (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'start')
        git(repo, 'remote', 'add', 'origin', str(bare))
        git(repo, 'push', '-q', '-u', 'origin', 'main')
        git(tmp, 'clone', '-q', str(bare), str(other))
        CF._cfg.cache_clear()
        state_m.init(repo)
        git(other, 'checkout', '-q', '-b', 'task/X1')  # the earlier attempt, pushed
        commit(other, 'a.txt', 'old attempt')
        git(other, 'push', '-q', 'origin', 'task/X1')
        old = git(bare, 'rev-parse', 'task/X1')
        git(repo, 'checkout', '-q', '-b', 'task/X1')  # the new attempt, conflicting
        commit(repo, 'a.txt', 'new attempt')
        out = push(repo, 'task/X1')
        check(out.startswith('pushed task/X1'), 'the new attempt is pushed', out)
        eq(git(bare, 'rev-parse', 'task/X1'), git(repo, 'rev-parse', 'HEAD'), 'the remote holds the new attempt')
        eq(git(bare, 'rev-parse', f'task/X1-prev-{old[:7]}'), old, 'the old attempt is kept on the remote')


if __name__ == '__main__':
    import sys
    sys.exit(report([test_stale_attempt]))
