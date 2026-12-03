#!/usr/bin/env python3
"""F620: a read-only command asks each git read once; any other git command forgets the answers."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, git, report  # noqa: E402

from agent_runner import git_memo, gitops  # noqa: E402


def _repo() -> Path:
    d = Path(tempfile.mkdtemp(prefix='ar-git-memo-'))
    git(d, 'init', '-q')
    git(d, 'commit', '-q', '--allow-empty', '-m', 'one')
    return d


def t_keeps():
    eq(git_memo.keeps(('rev-parse', 'main')), True, 'rev-parse is kept')
    eq(git_memo.keeps(('config', 'core.sshCommand')), True, 'a config get is kept')
    eq(git_memo.keeps(('config', 'a.b', 'c')), False, 'a config set is not')
    eq(git_memo.keeps(('config', '--unset', 'a.b')), False, 'a config --unset is not')
    eq(git_memo.keeps(('remote', 'get-url', 'origin')), True, 'remote get-url is kept')
    eq(git_memo.keeps(('status',)), False, 'status (the worktree) is not')
    eq(git_memo.keeps(('commit', '-m', 'x')), False, 'a commit is not')


def t_scope():
    d = _repo()
    first = gitops.git('rev-parse', 'HEAD', cwd=d).stdout
    git(d, 'commit', '-q', '--allow-empty', '-m', 'two')  # outside gitops: not seen by a memo
    check(gitops.git('rev-parse', 'HEAD', cwd=d).stdout != first, 'outside reads() nothing is kept')
    with git_memo.reads():
        a = gitops.git('rev-parse', 'HEAD', cwd=d)
        check(gitops.git('rev-parse', 'HEAD', cwd=d) is a, 'inside reads() a read is asked once')
        gitops.git('commit', '-q', '--allow-empty', '-m', 'three', cwd=d)
        b = gitops.git('rev-parse', 'HEAD', cwd=d)
        check(b is not a and b.stdout != a.stdout, 'a git write forgets the kept answers')
    eq(git_memo.ON, [], 'the scope ends with reads()')


sys.exit(report([t_keeps, t_scope]))
