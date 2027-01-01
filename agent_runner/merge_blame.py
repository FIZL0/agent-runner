"""F923: find every task of a red batch that fails the gate's failing tests by itself.

`blame` tests both halves of a red group with `merge_retry.bisect` (F902), each half in a worktree of its own
when a second gate slot is free (the merge worktree plus a kept `blame2` worktree), so k culprits cost about
two retest rounds of wall time instead of one culprit found per gate."""
from __future__ import annotations

import queue
import re
from pathlib import Path
from typing import Callable

from agent_runner import merge_retry


def free_slots() -> int:
    """Gate slots the search may use at once: 2 when the run allows more than one gate and memory is free."""
    from agent_runner.gate_pool import gates_max, memory_ok
    try:
        return 2 if gates_max() >= 2 and memory_ok() else 1
    except Exception:  # no run settings (a bare call): one at a time
        return 1


def blame(tids: list[str], dirs: list[Path], fails_in: Callable[[list[str], Path], bool | None],
          reset: Callable[[Path], None], slots: Callable[[], int] = free_slots) -> list[str]:
    """Every task of `tids` that fails alone. `fails_in(group, d)` builds and retests `group` in worktree `d`
    (None: it will not merge there); `dirs` are the worktrees to use (the first is the merge worktree; a
    second lets halves run at once); `reset(d)` puts one back on the base. Leaves every dir reset."""
    free: queue.Queue = queue.Queue()
    for d in dirs:
        free.put(d)

    def fails(group: list[str]) -> bool | None:
        d = free.get()
        try:
            return fails_in(group, d)
        finally:
            free.put(d)

    try:
        return merge_retry.bisect(list(tids), fails, failing=True, slots=lambda: min(slots(), len(dirs)))
    finally:
        for d in dirs:
            reset(d)


def failed_names(rc: int | None, said: str, names: list[str], pattern: str) -> bool | None:
    """Whether a retest (exit `rc`, output `said`) failed any of `names`; None when it did not run."""
    if rc is None:
        return None
    return bool(rc and set(re.findall(pattern, said, re.M)) & set(names))
