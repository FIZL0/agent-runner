"""B1067: is a person using this run? A run nobody uses yields the CPU (plat.low_priority).

In use: its tmux window is attached, or (outside tmux) it runs on a terminal, or (F736) its run page saw a request in the last RECENT seconds. AGENT_RUNNER_IN_USE=1/0
overrides all (tests, or a person who wants one fixed)."""
from __future__ import annotations

import os
import subprocess as sp
import sys
import time

from agent_runner import plat

RECENT = 600.0  # F736: seconds a run page or control session request keeps the run in use
SEEN: list = [0.0]  # monotonic time of the last such request


def touch() -> None:
    """F736: a person did something on the run page (or a control session through it): in use for RECENT."""
    SEEN[0] = time.monotonic()


def recent() -> bool:
    return SEEN[0] > 0 and time.monotonic() - SEEN[0] < RECENT

STATE: list = [None]  # the last priority applied: None (not yet), True (low), False (normal)


def in_use() -> bool:
    forced = os.environ.get('AGENT_RUNNER_IN_USE', '')
    if forced in ('0', '1'):
        return forced == '1'
    if recent():
        return True
    if os.environ.get('TMUX'):
        try:
            got = sp.run(['tmux', 'display', '-p', '#{session_attached}'], capture_output=True, text=True, timeout=2)
            return got.stdout.strip() not in ('', '0')
        except (OSError, sp.SubprocessError):
            return True
    try:
        return sys.stdin.isatty()
    except (OSError, ValueError):
        return False


def apply(log=None) -> None:
    """Run on every tick: the whole tree, sessions started since included, gets the priority."""
    low = not in_use()
    if low != STATE[0] and log:
        log('nobody is using this run: idle priority' if low else 'run in use: normal priority')
    plat.low_priority(low)  # every tick: sessions started since get it too
    STATE[0] = low
