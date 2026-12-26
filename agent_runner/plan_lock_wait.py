"""B1235: a plan lock another process holds too long skips a tick of the run; it never ends the run.

`plansync.locked` gives up after LOCK_WAIT s with `PlanLocked`. The run's loop catches it here: it logs who
holds the lock (pid and command), goes on with the next tick, and notifies once when the lock stays held past
NOTIFY_AFTER s; once the lock is free it logs so, and a later hold notifies anew.
"""
from __future__ import annotations

import time

from agent_runner.plansync import PlanLocked

NOTIFY_AFTER = 600  # s the plan lock may stay held before the person hears of it


class Guard:
    def __init__(self, log, alarm, now=time.time):
        self.log, self.alarm, self.now = log, alarm, now
        self.since: float | None = None
        self.told = False

    def tick(self, tick):
        """`tick()`, or None (go on) when it stopped on a held plan lock."""
        try:
            got = tick()
        except PlanLocked as e:
            now = self.now()
            if self.since is None:
                self.since = now
            who = e.holder or 'a process that did not say'
            held = int(now - self.since)
            self.log(f'the plan lock is held by {who}: this tick is skipped, the next one tries again '
                     f'(waiting {held}s)')
            if not self.told and now - self.since >= NOTIFY_AFTER:
                self.told = True
                self.alarm('The task list stays locked',
                           f'For {held // 60} minutes another process has held the plan lock ({who}), so the run '
                           'starts and finishes nothing. Stop that process if it hangs.')
            return None
        if self.since is not None:
            self.log(f'the plan lock is free again, after {int(self.now() - self.since)}s')
            self.since, self.told = None, False
        return got
