"""Watching memory: which processes the run started, and which of them to end (split out of watch.py, C92)."""

from __future__ import annotations

import os
from pathlib import Path

from agent_runner import plat
from agent_runner import state
from agent_runner.slots import GB, sids


def runner_procs() -> list[tuple[int, int, str]]:
    """(pid, resident bytes, command) of each process the run started, the agents themselves aside (Linux):
    one working in a worktree of ours (s1…, merge, merge2, fix…) or carrying a slot's AGENT_RUNNER=1."""
    home, out = str(state.SLOTS_DIR.resolve()), []
    for d in Path('/proc').iterdir():
        if not d.name.isdigit() or int(d.name) == os.getpid():
            continue
        try:
            cwd = os.readlink(d / 'cwd')
            ours = cwd == home or cwd.startswith(home + os.sep) or b'\0AGENT_RUNNER=1\0' in b'\0' + (d / 'environ').read_bytes()
            rss = next(int(l.split()[1]) * 1024 for l in (d / 'status').read_text().splitlines() if l.startswith('VmRSS:'))
        except (OSError, StopIteration, ValueError):
            continue
        if ours and not sids(args := plat.cmdline(int(d.name)) or []):
            out.append((int(d.name), rss, ' '.join(args).strip()[:100]))
    return out


def mem_hogs(procs: list[tuple[int, int, str]], avail: int, total: int) -> list[tuple[int, str]]:
    """Which of `procs` (`runner_procs`) `memory_watch` ends, each with why: any resident past `[run]
    proc_max_gb`; failing that, while less than `[run] min_free_mem_gb` is available, the biggest one (if it
    holds a GB: a leak outside the run is not the gates' to pay for one by one)."""
    cap = state.C.run['proc_max_gb']
    cap = total // 4 if cap == 'auto' else int(float(cap) * GB)
    out = [(p, f'{rss / GB:.1f} GB resident, past [run] proc_max_gb ({cap / GB:.0f} GB)')
           for p, rss, _ in procs if cap and rss > cap]
    floor = state.C.run['min_free_mem_gb'] * GB
    if not out and floor and avail < floor and procs:
        p, rss, _ = max(procs, key=lambda x: x[1])
        if rss >= GB:
            out.append((p, f"the run's biggest process ({rss / GB:.1f} GB) with {avail / GB:.1f} GB of memory "
                           f'left, under [run] min_free_mem_gb ({state.C.run["min_free_mem_gb"]} GB)'))
    return out
