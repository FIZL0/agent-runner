"""B1322: a slot a restarted run adopts whose session already ran `run finish` (or ask) is ended at once.

The Stop-hook waiter that ends a finished session went with the old run, so without this the session sits idle
for hours; once ended, the next tick reaps it and reads the end mark as a normal finish, so it merges.
"""
from __future__ import annotations

from agent_runner import plat
from agent_runner.tools import end_mark


def end_if_finished(n: int, pid: int, tid: str, c, log) -> bool:
    """End slot n's session (pid) when its end mark exists; True when it did."""
    if not ((em := end_mark(n, c)) and em.exists()):
        return False
    log(f'slot {n}: {tid} had already finished; ending its session so it merges')
    plat.terminate(pid)
    return True
