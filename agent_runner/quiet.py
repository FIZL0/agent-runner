"""B1097: stop a gate or fix session that hangs, not one that is slow.

`communicate` waits for a process like `pause_hold.communicate`, and ends the wait on the first of two rules:
- inactivity (the main rule): no new output in its output file and no CPU used by its session (the process
  group it started, Linux /proc) for `idle` seconds;
- total time (a high backstop): it ran `timeout` seconds.
A pause's held time counts for neither. It raises `Quiet` (a TimeoutExpired) whose `rule` says which fired.
"""
from __future__ import annotations

import os
import subprocess as sp
import time
from pathlib import Path

POLL = 30.0  # seconds between looks at the output and the CPU


class Quiet(sp.TimeoutExpired):
    """A wait ended by a rule: `rule` is 'idle' (no output and no CPU for `idle` s) or 'total' (ran `timeout` s)."""

    def __init__(self, cmd, timeout: float, rule: str):
        super().__init__(cmd, timeout)
        self.rule = rule


def session_cpu(sid: int) -> int | None:
    """Clock ticks of CPU the processes of session `sid` have used (their own and their reaped children's);
    None where /proc cannot tell (not Linux)."""
    proc = Path('/proc')
    if not (proc / 'self/stat').exists():
        return None
    total = 0
    for d in os.listdir(proc):
        if not d.isdigit():
            continue
        try:
            raw = (proc / d / 'stat').read_text()
        except OSError:
            continue
        f = raw[raw.rfind(')') + 2:].split()  # fields from the 3rd (state) on
        try:
            if int(f[3]) == sid:  # field 6: session id
                total += int(f[11]) + int(f[12]) + int(f[13]) + int(f[14])  # utime stime cutime cstime
        except (IndexError, ValueError):
            continue
    return total


def out_size(path) -> int:
    try:
        return os.path.getsize(path) if path else 0
    except OSError:
        return 0


def said(rule: str, idle: float, timeout: float) -> str:
    """The words for the run log: which rule stopped it."""
    if rule == 'idle':
        return f'no output and no CPU for {int(idle)}s ([run] idle_timeout)'
    return f'ran past its total limit of {int(timeout)}s'


def communicate(p, timeout: float | None, out=None, idle: float | None = None, poll: float | None = None):
    """`p.communicate()` under the two rules above; `out` is the file its output goes to. Without `idle` it is
    `pause_hold.communicate`, raising Quiet(rule='total') at `timeout`."""
    from agent_runner import pause_hold
    poll = poll or POLL
    start = time.time()
    held0 = pause_hold.held_total(start)
    last, held_last = start, held0
    seen = (out_size(out), session_cpu(p.pid))
    while True:
        now = time.time()
        held = pause_hold.held_total(now)
        waits = [poll]
        if timeout is not None:
            waits.append(start + timeout + (held - held0) - now)
        if idle:
            waits.append(last + idle + (held - held_last) - now)
        try:
            return p.communicate(timeout=max(0.01, min(waits)))
        except sp.TimeoutExpired:
            pass
        now = time.time()
        held = pause_hold.held_total(now)
        if timeout is not None and now >= start + timeout + (held - held0):
            raise Quiet(p.args, timeout, 'total')
        if idle:
            look = (out_size(out), session_cpu(p.pid))
            if look != seen:
                seen, last, held_last = look, now, held
            elif now >= last + idle + (held - held_last):
                raise Quiet(p.args, idle, 'idle')
