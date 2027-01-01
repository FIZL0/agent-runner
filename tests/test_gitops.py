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
from agent_runner.gitops import guard_main, push, sync_submodules  # noqa: E402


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


def test_submodule_bump() -> None:
    """B1206: a worktree whose merge bumps a submodule ends on the new submodule commit."""
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        sub, repo, wt = tmp / 'sub', tmp / 'repo', tmp / 'wt'
        sub.mkdir(); repo.mkdir()
        git(sub, 'init', '-q', '-b', 'main')
        commit(sub, 's.txt', 'one')
        git(repo, 'init', '-q', '-b', 'main')
        git(repo, '-c', 'protocol.file.allow=always', 'submodule', 'add', '-q', str(sub), 'extern/sub')
        git(repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'add sub')
        git(repo, 'worktree', 'add', '-q', str(wt), '-b', 'gate')
        git(wt, '-c', 'protocol.file.allow=always', 'submodule', 'update', '--init')
        commit(sub, 's.txt', 'two')
        new = git(sub, 'rev-parse', 'HEAD')
        git(repo, 'checkout', '-q', '-b', 'task/X2')
        git(repo / 'extern/sub', 'fetch', '-q', 'origin')
        git(repo / 'extern/sub', 'checkout', '-q', new)
        git(repo, 'add', 'extern/sub')
        git(repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'bump')
        git(wt, '-c', 'user.name=t', '-c', 'user.email=t@t', 'merge', '-q', '--no-edit', 'task/X2')
        check(git(wt / 'extern/sub', 'rev-parse', 'HEAD') != new, 'a plain merge leaves the submodule stale')
        eq(sync_submodules(wt), '', 'the update runs clean')
        eq(git(wt / 'extern/sub', 'rev-parse', 'HEAD'), new, 'the gate worktree ends on the new submodule commit')


def test_main_guard() -> None:
    """F934: a slot session's commit in the main checkout is refused; in its worktree it goes through."""
    import os
    import subprocess
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        repo, wt = tmp / 'repo', tmp / 'wt'
        repo.mkdir()
        git(repo, 'init', '-q', '-b', 'main')
        commit(repo, 'a.txt', 'one')
        git(repo, 'worktree', 'add', '-q', str(wt), '-b', 'task/X3')
        check(bool(guard_main(repo)), 'the hook is installed')
        eq(guard_main(repo), '', 'a second call changes nothing')
        env = {**os.environ, 'AGENT_RUNNER_SLOT': '1'}
        env.pop('AGENT_RUNNER_MAIN_OK', None)

        def slot_commit(d: Path) -> int:
            (d / 'b.txt').write_text('x', encoding='utf-8')
            subprocess.run(['git', 'add', 'b.txt'], cwd=str(d), env=env, check=True)
            return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'b'],
                                  cwd=str(d), env=env, capture_output=True).returncode
        check(slot_commit(repo) != 0, 'a slot session cannot commit in the main checkout')
        eq(slot_commit(wt), 0, 'a slot session commits in its worktree')
        plain = {k: v for k, v in env.items() if k != 'AGENT_RUNNER_SLOT'}
        eq(subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'runner'],
                          cwd=str(repo), env=plain, capture_output=True).returncode, 0, 'the runner still commits there')


if __name__ == '__main__':
    import sys
    sys.exit(report([test_stale_attempt, test_submodule_bump, test_main_guard]))
