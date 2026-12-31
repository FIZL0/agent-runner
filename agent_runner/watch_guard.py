"""The memory guard thread and the names of the tests it ends (split from watch.py, C119)."""

from __future__ import annotations

import os
import signal
import subprocess as sp
import time
from pathlib import Path

from agent_runner import shared_tools, state
from agent_runner.state import C, log, SLOTS_DIR
from agent_runner.slots import GB
from agent_runner.watch_mem import runner_procs, mem_hogs, gate_pids, shortage_turn

MEM_EVERY = 10  # seconds between memory_watch's looks


def memory_watch() -> None:
    """End a runaway before it takes the machine (Linux): every MEM_EVERY s, `mem_hogs`' picks get SIGKILL,
    that process alone, so its gate or session sees one test die and goes on. A test that walked a looping
    tree in RAM held 52 GB in each of three slots' gates (openmx, 11-10), and the desktop's OOM handling
    ended other work for it."""
    while True:
        time.sleep(MEM_EVERY)
        try:
            shared_tools.prune()
            shared_tools.say_memory()  # B184: once, about a task that keeps waiting for memory
        except Exception as e:  # noqa: BLE001 - the next look tries again
            log(f'memory: {e}')
        run = getattr(state.C, 'run', None)  # B1342: read at call time; None in tests that never load a config
        if not run or not (run.get('proc_max_gb') or run.get('min_free_mem_gb')):
            continue
        try:
            info = {l.split(':')[0]: int(l.split()[1]) * 1024 for l in Path('/proc/meminfo').read_text().splitlines()}
            procs = runner_procs()
            hogs = mem_hogs(procs, info['MemAvailable'], info['MemTotal'], gate_pids(procs))
        except (OSError, ValueError, IndexError, KeyError):
            continue
        if any('min_free_mem_gb' in why for _, why in hogs) and not shortage_turn():
            hogs = []  # B1304a: another run's guard just acted on this shortage; one acts per machine
        for pid, why in hogs:
            rss, cmd = next((r, c) for p, r, c in procs if p == pid)
            cut, cwd = thread_names(pid), plat_cwd(pid)
            log(f'ended pid {pid}, {why}: {cmd}')
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
            home = str(SLOTS_DIR.resolve()) + os.sep
            where = cwd[len(home):].split(os.sep)[0] if cwd.startswith(home) else cwd
            for name in test_names(cmd.split(' ')[0], cut, cwd):
                log(f'{name}: the test it was running; a task to fix it is filed at the next merge')
                HOGS.setdefault(name, (f'{rss / GB:.0f}', where))


HOGS: dict[str, tuple[str, str]] = {}  # a test memory_watch ended -> (GB it held, the worktree): `file_flaky` files it


def plat_cwd(pid: int) -> str:
    try:
        return os.readlink(f'/proc/{pid}/cwd')
    except OSError:
        return ''


def thread_names(pid: int) -> set[str]:
    """The names of `pid`'s threads but its main one's: a Rust test binary names each test's thread after the
    test (cut to 15 characters by the kernel)."""
    try:
        main = Path(f'/proc/{pid}/comm').read_text().strip()
        return {n for t in Path(f'/proc/{pid}/task').iterdir() if (n := (t / 'comm').read_text().strip()) != main}
    except OSError:
        return set()


def test_names(exe: str, cut: set[str], cwd: str) -> list[str]:
    """The whole names of the tests whose threads are `cut`, from the binary's own `--list`; none when `exe`
    is not a test binary (a build, a tool) or no test matches."""
    if not cut or not exe:
        return []
    try:
        ls = sp.run([exe, '--list', '--format', 'terse'], capture_output=True, text=True, timeout=60,
                    cwd=cwd or None, stdin=sp.DEVNULL).stdout
    except (OSError, sp.SubprocessError, ValueError):
        return []
    names = [l[:-len(': test')] for l in ls.splitlines() if l.endswith(': test')]
    return sorted({n for c in cut for n in names if n.startswith(c)} if len(names) else set())

