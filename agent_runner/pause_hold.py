"""B1001: Pause holds everything in place. While paused, each running agent's process group is stopped (SIGSTOP)
where it is; Go on continues them (SIGCONT). Windows has no such signal: there pause only holds the run's steps."""
from __future__ import annotations

import os
import signal

FROZEN: set[int] = set()  # the process groups this run stopped, so Go on continues just those
_FIRST = [False]
KEEP: set[int] = set()  # B1054: the sessions (by process group / session id) that asked for the pause: never stopped


def caller() -> str:
    """B1054: the pids above the process running `pause`, comma-joined ('' when unknown). The agent the run started
    is one of them (Claude Code runs each command in a session of its own, so the session id alone is not it)."""
    pids, pid = [], os.getpid()
    for _ in range(64):
        try:
            stat = open(f'/proc/{pid}/stat', encoding='utf-8').read().rsplit(')', 1)[1].split()
            pid = int(stat[1])  # the parent
        except (OSError, ValueError, IndexError):
            break
        if pid <= 1:
            break
        pids.append(pid)
    return ','.join(map(str, pids))


def _signal(pid: int, sig) -> bool:
    try:
        if os.name != 'nt':  # T42: guarded for the POSIX scan; freeze/thaw never call this on Windows
            os.killpg(pid, sig)
            return True
        raise OSError  # F657: on Windows fall back to os.kill below
    except (OSError, AttributeError):
        try:
            os.kill(pid, sig)
            return True
        except (OSError, AttributeError):
            return False


def own_key(keys: list[str]) -> list[str]:
    """B1054: `p on` becomes `p on <the pids above this command>`, so the run never stops the session that paused it."""
    return [f'p on {pids}' if k == 'p on' and (pids := caller()) else k for k in keys]


def freeze(procs: dict) -> list[int]:
    """Stop every running session's process group not stopped yet; the pids newly stopped."""
    if os.name == 'nt':
        return []
    done = []
    for p in procs.values():
        pid = p[0]
        if pid not in FROZEN and pid not in KEEP and _signal(pid, signal.SIGSTOP):
            FROZEN.add(pid)
            done.append(pid)
    return done


def thaw(procs: dict | None = None) -> list[int]:
    """Continue every process group freeze stopped; the pids. The held time counts as no stall: each session's
    transcript is marked as touched now, so the stall watch counts its quiet from Go on."""
    done = sorted(FROZEN)
    if not _FIRST[0]:  # the first look of this run: a session an earlier, paused run left stopped carries on too
        _FIRST[0] = True
        for p in (procs or {}).values():
            if p[0] not in FROZEN:
                _signal(p[0], signal.SIGCONT)
    for pid in done:
        _signal(pid, signal.SIGCONT)
    if done:
        from agent_runner import watch
        for p in (procs or {}).values():
            if p[0] in FROZEN:
                try:
                    if (t := watch.transcript(p[1])) and os.path.exists(t):
                        os.utime(t)
                except (OSError, ValueError, TypeError, AttributeError):  # no config (a test), no transcript
                    pass
    FROZEN.clear()
    KEEP.clear()
    return done
