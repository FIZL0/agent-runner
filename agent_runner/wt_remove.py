"""B977: remove a git worktree, retrying a few times: on Windows a file a dying process still holds open
(a session log, an editor) makes the first `git worktree remove` fail; a short wait usually frees it."""
from __future__ import annotations

import shutil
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


def drop_take_worktree(d, remove=remove_worktree) -> None:
    """B1328a: remove a take worktree for sure: retried, and when git still fails, the folder goes and
    `git worktree prune` forgets it, so it never holds the task."""
    if remove(d, '--force').returncode and remove(d, '--force').returncode:
        shutil.rmtree(d, ignore_errors=True)
        git('worktree', 'prune')
