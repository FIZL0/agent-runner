#!/usr/bin/env python3
"""B1377: a task sent back by the B1332 re-check is parked as wip/<ID> even when .git/config is locked by
another git at that moment (git branch -M then exits 128 with the branch already renamed)."""
import subprocess
import sys
import tempfile
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import gitops  # noqa: E402
from agent_runner.loop import park_branch  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


def repo(d: Path):
    subprocess.run(['git', 'init', '-q', '-b', 'main', str(d)], check=True)
    for k, v in (('user.name', 't'), ('user.email', 't@t')):
        subprocess.run(['git', '-C', str(d), 'config', k, v], check=True)
    subprocess.run(['git', '-C', str(d), 'commit', '-q', '--allow-empty', '-m', 'a'], check=True)
    subprocess.run(['git', '-C', str(d), 'branch', 'task/X1'], check=True)
    return partial(gitops.git, cwd=d)


def heads(g):
    return set(g('for-each-ref', '--format=%(refname:short)', 'refs/heads/').stdout.split())


with tempfile.TemporaryDirectory() as t:
    g = repo(Path(t) / 'a')
    check('a plain rename parks it', park_branch('X1', 'wip/X1', git=g) == '' and heads(g) == {'main', 'wip/X1'})

with tempfile.TemporaryDirectory() as t:
    d = Path(t) / 'b'
    g = repo(d)
    (d / '.git' / 'config.lock').write_text('')  # another git is writing the config right now
    err = park_branch('X1', 'wip/X1', git=g)
    check(f'a locked config still parks it (said {err!r})', err == '' and heads(g) == {'main', 'wip/X1'})
    (d / '.git' / 'config.lock').unlink()

with tempfile.TemporaryDirectory() as t:
    g = repo(Path(t) / 'c')
    err = park_branch('NOPE', 'wip/NOPE', git=g)
    check(f"a real failure says git's error ({err!r})", bool(err) and 'wip/NOPE' not in heads(g))

sys.exit(1 if fails else 0)
