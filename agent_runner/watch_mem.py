"""Watching memory: which processes the run started, and which of them to end (split out of watch.py, C92)."""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

from agent_runner import plat
from agent_runner import state
from agent_runner.slots import GB, sids

SHORTAGE_GAP = 30  # s: after one guard on the machine ends a process for low memory, the others wait this long


def _under(path: str, top: str) -> bool:
    return path == top or path.startswith(top + os.sep)


def runner_procs() -> list[tuple[int, int, str]]:
    """(pid, resident bytes, command) of each process this project's run started, the agents themselves aside
    (Linux): one working in a worktree of ours (s1…, merge, merge2, fix…), one whose AGENT_RUNNER_WORKTREE is one of
    ours, or one carrying AGENT_RUNNER=1 inside this repo. B1304a: AGENT_RUNNER=1 alone is any project's slot, so
    another run's work is never counted (nor ended) here."""
    home, root, out = str(state.SLOTS_DIR.resolve()), str(Path(state.C.root).resolve()), []
    seen: dict[int, tuple[int, bool, str]] = {}
    for d in Path('/proc').iterdir():
        if not d.name.isdigit() or int(d.name) == os.getpid():
            continue
        try:
            cwd = os.readlink(d / 'cwd')
            ours = _under(cwd, home)
            if not ours:
                # B1355: a process's environment never changes after it starts: read it once per process (its
                # /proc folder's time tells a reused pid), not every look, on a machine of thousands
                pid, born = int(d.name), d.stat().st_ctime_ns
                if (got := _ENV_SEEN.get(pid)) and got[0] == born:
                    flag, wt_dir = got[1], got[2]
                else:
                    env = b'\0' + (d / 'environ').read_bytes()
                    wt = re.search(rb'\0AGENT_RUNNER_WORKTREE=([^\0]*)', env)
                    flag, wt_dir = b'\0AGENT_RUNNER=1\0' in env, os.fsdecode(wt.group(1)) if wt else ''
                seen[pid] = (born, flag, wt_dir)
                ours = (bool(wt_dir) and _under(wt_dir, home)) or (flag and _under(cwd, root))
            if not ours:
                continue  # B1355: no status read for the thousands of processes not ours
            rss = next(int(l.split()[1]) * 1024 for l in (d / 'status').read_text().splitlines() if l.startswith('VmRSS:'))
        except (OSError, StopIteration, ValueError):
            continue
        if ours and not sids(args := plat.cmdline(int(d.name)) or []):
            out.append((int(d.name), rss, ' '.join(args).strip()[:100]))
    _ENV_SEEN.clear()
    _ENV_SEEN.update(seen)  # the ended processes drop out
    return out


_ENV_SEEN: dict[int, tuple[int, bool, str]] = {}  # B1355: pid -> (its start, AGENT_RUNNER=1, its AGENT_RUNNER_WORKTREE)


def gate_pids(procs: list[tuple[int, int, str]]) -> set[int]:
    """B1304a: which of `procs` belong to a merge gate (working in the merge worktree, merge or mergeN): the
    compiler, linker and tests a merge waits on, never ended for low memory."""
    home, out = str(state.SLOTS_DIR.resolve()), set()
    for p, _, _ in procs:
        try:
            cwd = os.readlink(f'/proc/{p}/cwd')
        except OSError:
            continue
        if _under(cwd, home) and re.fullmatch(r'merge\d*', cwd[len(home) + 1:].split(os.sep)[0]):
            out.add(p)
    return out


def mem_hogs(procs: list[tuple[int, int, str]], avail: int, total: int,
             gates: set[int] | frozenset = frozenset()) -> list[tuple[int, str]]:
    """Which of `procs` (`runner_procs`) `memory_watch` ends, each with why: any resident past `[run]
    proc_max_gb`; failing that, while less than `[run] min_free_mem_gb` is available, the biggest one (if it
    holds a GB: a leak outside the run is not the gates' to pay for one by one) that is not a merge gate's
    (`gates`, B1304a: low memory holds new sessions and gates first, through machine_budget, and never ends a gate's
    build)."""
    cap = state.C.run['proc_max_gb']
    cap = total // 4 if cap == 'auto' else int(float(cap) * GB)
    out = [(p, f'{rss / GB:.1f} GB resident, past [run] proc_max_gb ({cap / GB:.0f} GB)')
           for p, rss, _ in procs if cap and rss > cap]
    floor = state.C.run['min_free_mem_gb'] * GB
    rest = [x for x in procs if x[0] not in gates]
    if not out and floor and avail < floor and rest:
        p, rss, _ = max(rest, key=lambda x: x[1])
        if rss >= GB:
            out.append((p, f"the run's biggest process ({rss / GB:.1f} GB) with {avail / GB:.1f} GB of memory "
                           f'left, under [run] min_free_mem_gb ({state.C.run["min_free_mem_gb"]} GB)'))
    return out


def shortage_turn(d: Path | None = None, now: float | None = None) -> bool:
    """B1304a: one guard per machine acts on a low-memory spell. True when this run may end a process for it now
    (and it is noted, in machine_budget's shared folder), False when another run's guard did so in the last
    SHORTAGE_GAP s: its kill frees memory, and every run killing for the same shortage would end far more than
    needed. Unwritable folder: True, as before."""
    from agent_runner import machine_budget as MB
    d, now = d or MB.budget_dir(), time.time() if now is None else now
    f = d / 'memory-guard'
    try:
        d.mkdir(parents=True, exist_ok=True)
        fd = os.open(f, os.O_RDWR | os.O_CREAT, 0o644)
    except OSError:
        return True
    try:
        if not plat.WINDOWS:
            try:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX)
            except (ImportError, OSError):
                pass
        try:
            last = float(os.read(fd, 64).decode() or 0)
        except ValueError:
            last = 0.0
        if 0 <= now - last < SHORTAGE_GAP:
            return False
        os.lseek(fd, 0, os.SEEK_SET)
        os.ftruncate(fd, 0)
        os.write(fd, f'{now}'.encode())
        return True
    finally:
        os.close(fd)
