"""B1001: Pause holds everything in place. While paused, each running agent's process group is stopped (SIGSTOP)
where it is; Go on continues them (SIGCONT). Windows has no such signal: there pause only holds the run's steps."""
from __future__ import annotations

import os
import signal
from contextlib import contextmanager
from pathlib import Path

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
    return [f'{k} {pids}' if k in ('p on', 'p alone') and (pids := caller()) else k for k in keys]


def freeze(procs: dict, extra: list[int] | None = None) -> list[int]:
    """Stop every running session's process group not stopped yet; the pids newly stopped. B1066: with them
    every other process group the run owns (`owned`: merge gates, fix and release sessions, retests)."""
    if os.name == 'nt':
        return []
    done = []
    for pid in [*(p[0] for p in procs.values()), *(owned() if extra is None else extra)]:
        if pid not in FROZEN and pid not in KEEP:
            cg = _scope_cgroup(pid)  # B1248b: freeze the slot's whole scope first, setsid children too
            if _signal(pid, signal.SIGSTOP):
                FROZEN.add(pid)
                done.append(pid)
                if cg and _cg_freeze(cg, True):
                    CGROUPS[pid] = cg
    return done


CGROUPS: dict[int, str] = {}  # B1248b: pid -> the slot scope's cgroup dir this run froze


def _scope_cgroup(pid: int) -> str | None:
    """B1248b: the cgroup v2 dir of `pid`'s own systemd scope, when it has one apart from this run's: freezing it
    holds every process in it, those that left the process group (setsid, a background build) too."""
    try:
        mine = Path('/proc/self/cgroup').read_text().splitlines()
        theirs = Path(f'/proc/{pid}/cgroup').read_text().splitlines()
    except OSError:
        return None
    rel = next((ln[3:] for ln in theirs if ln.startswith('0::')), '')
    own = next((ln[3:] for ln in mine if ln.startswith('0::')), '')
    if not rel.endswith('.scope') or rel == own or own.startswith(rel + '/'):
        return None
    d = '/sys/fs/cgroup' + rel
    return d if os.path.exists(d + '/cgroup.freeze') else None


def _cg_freeze(d: str, on: bool) -> bool:
    try:
        with open(d + '/cgroup.freeze', 'w', encoding='utf-8') as f:
            f.write('1' if on else '0')
        return True
    except OSError:
        return False


def owned() -> list[int]:
    """B1066: the process groups the run started beside its slots' sessions: the merge gates running (each in a
    group of its own) and what a merge thread waits on (`freeze.run`: a fix, repair or release session, a retest)."""
    out: list[int] = []
    try:
        from agent_runner import freeze as F, merge, plat
        out += [s['pid'] for s in merge.gate_runs() if s.get('pid') and plat.alive(s['pid'])]
        out += list(F.PROCS)
    except Exception:  # noqa: BLE001  (no config: a test, or no notes dir yet)
        pass
    return [p for p in out if isinstance(p, int) and p > 1 and p != os.getpgrp()]


def forced() -> bool:
    from agent_runner import state
    return state.forced()


def hold_start() -> None:
    """B1066: a thread other than the loop's waits here before it starts a process while the run is paused (a
    stop now lets it go: the stop ends it). The loop's own thread never waits: it reads the key that goes on."""
    import threading
    import time
    from agent_runner import state
    if threading.current_thread() is threading.main_thread():
        return
    while state.PAUSED[0] and not forced():
        time.sleep(1)


TOTAL = [0.0]  # B1066: seconds paused in pauses that ended


@contextmanager
def go_on():
    """B1066: `hold_start` as a with part: what it holds starts once the run is not paused."""
    hold_start()
    yield


def communicate(p, timeout: float | None):
    """B1066: `p.communicate(timeout)`, with the time a pause held it not counted: a gate stopped for an hour
    is not one that ran past its limit. Raises TimeoutExpired as communicate does."""
    import subprocess as sp
    import time
    if timeout is None:
        return p.communicate()
    start, held0 = time.time(), held_total(time.time())
    while True:
        now = time.time()
        left = start + timeout + (held_total(now) - held0) - now
        try:
            return p.communicate(timeout=max(0.01, min(left, 30.0)))
        except sp.TimeoutExpired:
            now = time.time()
            if now >= start + timeout + (held_total(now) - held0):
                raise


def held_total(now: float) -> float:
    """B1066: seconds this run has been paused so far: a wait's time limit is moved on by what a pause held it."""
    return TOTAL[0] + (now - SINCE[0] if SINCE[0] is not None else 0.0)


def thaw(procs: dict | None = None) -> list[int]:
    """Continue every process group freeze stopped; the pids. The held time counts as no stall: each session's
    transcript is marked as touched now, so the stall watch counts its quiet from Go on."""
    done = sorted(FROZEN)
    if not _FIRST[0]:  # the first look of this run: a session an earlier, paused run left stopped carries on too
        _FIRST[0] = True
        for p in (procs or {}).values():
            if p[0] not in FROZEN:
                if (cg := _scope_cgroup(p[0])):
                    _cg_freeze(cg, False)  # B1248b: a scope an earlier, paused run froze
                _signal(p[0], signal.SIGCONT)
    for pid in done:
        if (cg := CGROUPS.pop(pid, None)):
            _cg_freeze(cg, False)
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


# F715: a task can ask to run alone: the other sessions are held (as with pause), its own keeps going, and the hold
# ends by itself once that session ends. A pause older than STALE seconds is flagged once in the log and in STATE.
ALONE = [False]
SINCE: list[float | None] = [None]
STALE = 30 * 60
_STALE_SAID = [False]


def started(now: float, alone: bool = False) -> None:
    """The run was just paused (alone: by a task that asked to run alone)."""
    SINCE[0], ALONE[0], _STALE_SAID[0] = now, alone, False


def let_go() -> list[int]:
    """F715: continue the stopped process groups now in KEEP (a task that asks to run alone while already held)."""
    done = sorted(FROZEN & KEEP)
    for pid in done:
        if (cg := CGROUPS.pop(pid, None)):
            _cg_freeze(cg, False)
        _signal(pid, signal.SIGCONT)
        FROZEN.discard(pid)
    return done


def ended(now: float | None = None) -> None:
    if SINCE[0] is not None:
        import time
        TOTAL[0] += max(0.0, (time.time() if now is None else now) - SINCE[0])
    SINCE[0], ALONE[0], _STALE_SAID[0] = None, False, False


def _up(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except (OSError, ValueError):
        return False


def alone_over(procs: dict) -> bool:
    """True when a run-alone hold has no session of its own left: none of the run's sessions it kept is still up."""
    if not ALONE[0]:
        return False
    return not any(p[0] in KEEP and _up(p[0]) for p in procs.values())


def stale(now: float) -> str:
    """Once per pause, a line when it has lasted over STALE seconds ('' otherwise)."""
    if SINCE[0] is None or _STALE_SAID[0] or now - SINCE[0] < STALE:
        return ''
    _STALE_SAID[0] = True
    return (f'paused for {int((now - SINCE[0]) // 60)} min: everything is still held; p (or `pause --off`) goes on, '
            'and a task that needs the run to itself can send `agent-runner key "p alone"` instead')


def paused_since() -> float | None:
    return SINCE[0]


# B1066: a pause reaches every run of the project, a `run --force` one too: `p` there writes <notes>/PAUSE (the
# pids it keeps in it) and each run follows that file on its next pass, as every run follows the STOP file.
SEEN: list[bool | None] = [None]  # the PAUSE file's state this run last followed or wrote


def path():
    from agent_runner.state import C
    return C.notes('PAUSE')


def share(on: bool) -> None:
    """Every run of the project is paused (on) or goes on: the PAUSE file, written or removed."""
    try:
        if on:
            path().write_text(','.join(map(str, sorted(KEEP))) + '\n', encoding='utf-8')
        else:
            path().unlink(missing_ok=True)
        SEEN[0] = on
    except Exception:  # noqa: BLE001  (no config: a test)
        pass


def shared() -> tuple[bool, set[int]] | None:
    """What another run asked since this one last looked: (paused, the pids it keeps), or None when nothing changed
    (a pause this run took alone, as `no_commits` does, is left as it is)."""
    try:
        f = path()
        on = f.exists()
        keep = {int(p) for p in f.read_text(encoding='utf-8').strip().split(',') if p.isdigit()} if on else set()
    except Exception:  # noqa: BLE001
        return None
    if on == SEEN[0]:
        return None
    SEEN[0] = on
    return on, keep
