"""B1207: a task with an `after:` dependency is not merged while that dependency's work is not on the shared branch.

A ticked box is not enough (iFizBox F600b took four repair sessions because F600a was ticked but unmerged): the merge
waits while the dependency's own task branch is still there (it is about to merge), and is left alone with a reason
when the dependency has no branch either, so it is neither landed nor on its way."""

from __future__ import annotations

import time

POLL = 10            # s: how often a held merge looks again
LIMIT = 4 * 3600     # s: the longest a merge waits for a dependency's branch to land before it is left alone


def _after(tid: str) -> tuple:
    from agent_runner.merge_run import after_ids
    return after_ids(tid)


def _on_main(dep: str, branch: str) -> bool:
    try:
        from agent_runner import no_commits
        return no_commits.landed(dep, branch)
    except Exception:  # noqa: BLE001 - unknown counts as not there
        return False


def _has_branch(dep: str) -> bool:
    try:
        from agent_runner.state import git
        return git('rev-parse', '--verify', '--quiet', f'refs/heads/task/{dep}').returncode == 0
    except Exception:  # noqa: BLE001
        return False


def missing(tid: str, branch: str, after=None, on_main=None, landed=()) -> list[str]:
    """The `after:` tasks of `tid` whose work is not on `branch` (nor landed in this run)."""
    on_main = on_main or _on_main
    return [d for d in (_after(tid) if after is None else after) if d not in landed and not on_main(d, branch)]


def hold(tid: str, branch: str, *, after=None, on_main=None, has_branch=None, landed=(), log=None,
         poll: float = POLL, limit: float = LIMIT, sleep=time.sleep, clock=time.monotonic) -> str:
    """Wait while a dependency of `tid` is not on `branch` but its task branch exists; '' once all are there,
    else why the merge of `tid` is left alone (a dependency with no branch, or the wait ran out)."""
    has_branch = has_branch or _has_branch
    end, said = clock() + limit, False
    while deps := missing(tid, branch, after, on_main, landed):
        gone = [d for d in deps if not has_branch(d)]
        if gone or clock() >= end:
            return (f'held: it is after {", ".join(gone or deps)}, whose work is not on {branch}; '
                    'it merges once that has landed')
        if not said and log:
            log(f'{tid}: waits to merge until {", ".join(deps)} has landed on {branch}')
        said = True
        sleep(poll)
    return ''
