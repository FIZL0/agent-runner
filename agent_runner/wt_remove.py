"""B977: remove a git worktree, retrying a few times: on Windows a file a dying process still holds open
(a session log, an editor) makes the first `git worktree remove` fail; a short wait usually frees it."""
from __future__ import annotations

import time

from agent_runner.state import git

TRIES, WAIT = 5, 0.5


def remove_worktree(d, *flags: str, tries: int = TRIES, wait: float = WAIT, nap=time.sleep):
    """`git worktree remove [flags] d`, up to `tries` times with `wait` seconds between; returns the last result."""
    for i in range(tries):
        r = git('worktree', 'remove', *flags, str(d))
        if not r.returncode or i == tries - 1:
            return r
        nap(wait)
    return r
