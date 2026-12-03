"""F620: one answer per git read within a read-only command (`status`, the bare `plan`).

On Windows each git process costs about 80 ms to start, and `status` asked the same few questions
(`remote get-url`, `config core.sshCommand`, `rev-parse main`, `show main:plan/TODO.md`) nine times over:
about 90 git processes, 9 s on the work laptop. Inside `reads()` a read whose answer only a git command
can change is asked once; any other git command (a fetch, a commit, a ref update) forgets every answer,
so what this process changes it reads again. Outside `reads()` (the run loop, every test) nothing is kept.
"""
from __future__ import annotations

from contextlib import contextmanager

ON: list[dict] = []  # the answers of the open reads() scope: (cwd, args) -> CompletedProcess

# reads of refs, objects and config: not the worktree (`status`, `diff`), which edits change without git
_READS = {'rev-parse', 'show', 'for-each-ref', 'symbolic-ref', 'rev-list', 'merge-base', 'cat-file', 'show-ref'}


def keeps(a: tuple) -> bool:
    """Whether git `a` is a read whose answer can be kept until the next other git command."""
    if not a:
        return False
    if a[0] in _READS:
        return a[0] != 'rev-parse' or '--show-toplevel' not in a
    if a[0] == 'remote':
        return a[1:2] == ('get-url',)
    if a[0] == 'config':  # a get: `config KEY` or `config --get-regexp RE`, never a set
        return (len(a) == 2 and not a[1].startswith('-')) or (len(a) == 3 and a[1] in ('--get', '--get-regexp'))
    if a[0] == 'branch':
        return a[1:] == ('--show-current',)
    return False


def call(a: tuple, cwd, kw: dict, run):
    """`run()` for git `a`, or the kept answer inside reads(); `kw` with more than the text encoding
    (input, env, timeout) is never kept."""
    if not ON:
        return run()
    memo = ON[-1]
    if not keeps(a) or set(kw) - {'encoding', 'errors'}:
        memo.clear()
        return run()
    key = (str(cwd), a)
    if key not in memo:
        memo[key] = run()
    return memo[key]


@contextmanager
def reads():
    ON.append({})
    try:
        yield
    finally:
        ON.pop()
