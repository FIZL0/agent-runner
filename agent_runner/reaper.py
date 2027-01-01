"""B1314: what a session or a merge gate starts ends with it, whatever it did to detach itself.

A leftover used to be found by its environment (`watch_temp.end_orphans`), its process group or its scope. Chromium
defeats all three: it writes its title over its environment, starts its own group and moves itself to its own systemd
scope. So the process above a session (the slot shim) or a gate (this file run as a script) becomes a child
subreaper: Linux gives it every process below it whose parent ends, and nothing below can undo that. What a service
manager or a container engine starts on request was never below it, so it is not covered.

Standard library only and no agent_runner import: gates run it by path (`gate_argv`)."""
from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

KEEP_ENV = 'AGENT_RUNNER_DETACHED'  # set by plat.spawn_detached: a run, page or chat started from a chat outlives it
HEADLESS_IDLE = 1800.0          # s a headless browser whose starter ended lives on in a session quiet as long
LOOK_EVERY = 60.0               # s between the looks of `watch`
RUNNER = re.compile(r'(?:^|\0)(?:-m\0agent_runner|[^\0]*/(?:agent-runner|run))\0(?:(?:run|home|page-only)\0|$)')  # its argv
GRACE = 3.0                     # s between SIGTERM and SIGKILL
STOP_GRACE = 0.5                # the same once told to stop: `stop --force` kills this process itself after 1.5 s


def adopt() -> bool:
    """Make this process the one its orphaned descendants are given to. False where that is not possible."""
    if not sys.platform.startswith('linux'):
        return False
    try:
        import ctypes
        return ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0) == 0  # PR_SET_CHILD_SUBREAPER
    except (OSError, AttributeError, ImportError):
        return False


def table() -> dict[int, tuple[int, str, str]]:
    """Every process: pid -> (parent, state, start time)."""
    out = {}
    for f in Path('/proc').glob('[0-9]*/stat'):
        try:
            v = f.read_text(errors='replace').rsplit(')', 1)[1].split()
            out[int(f.parent.name)] = (int(v[1]), v[0], v[19])
        except (OSError, IndexError, ValueError):
            pass
    return out


def _read(pid: int, name: str) -> str:
    try:
        return Path(f'/proc/{pid}/{name}').read_bytes().decode(errors='replace')
    except OSError:
        return ''


def headless(pid: int) -> bool:
    return '--headless' in _read(pid, 'cmdline')


def persons(pid: int) -> bool:
    """`pid`, started from a chat, is the person's to end: a run or page (KEEP_ENV, or typed in the chat's shell), a tmux server, or an app with a
    window. A headless browser never is."""
    if headless(pid):
        return False
    if RUNNER.search(_read(pid, 'cmdline')) or f'{KEEP_ENV}=1' in _read(pid, 'environ').split('\0') or _read(pid, 'comm').startswith('tmux: server'):
        return True
    unit = _read(pid, 'cgroup').strip().rsplit('/', 1)[-1]
    if unit.startswith('app-') and unit.endswith('.scope') and unit != _read(os.getpid(), 'cgroup').strip().rsplit('/', 1)[-1]:
        return True
    maps = _read(pid, 'maps')
    return 'libwayland-client' in maps or 'libX11.so' in maps


def below(root: int, everything: bool = True, procs: dict | None = None) -> list[int]:
    """The processes below `root`, zombies left out; unless `everything`, without the person's (`persons`) and
    what is below those."""
    procs = table() if procs is None else procs
    kids: dict[int, list[int]] = {}
    for p, (parent, *_) in procs.items():
        kids.setdefault(parent, []).append(p)
    out, todo = [], list(kids.get(root, []))
    while todo:
        p = todo.pop()
        if procs[p][1] in 'ZX':
            continue
        if not everything and persons(p):
            continue
        out.append(p)
        todo += kids.get(p, [])
    return out


def _signal(pids: list[int], sig: int) -> None:
    for p in pids:
        try:
            os.kill(p, sig)
        except OSError:
            pass


def _collect(but: int = 0) -> None:
    """Wait for this process's children that have ended, except `but`."""
    me = os.getpid()
    for p, (parent, state, _) in table().items():
        if parent == me and state == 'Z' and p != but:
            try:
                os.waitpid(p, os.WNOHANG)
            except OSError:
                pass


def end_below(everything: bool = True, grace: float = GRACE, limit: float = 10.0) -> list[str]:
    """End all that is left below this process (`below`): SIGTERM, then SIGKILL after `grace` s, looking again until
    nothing is left, as one that is ending may start another. What was ended, as 'pid command'."""
    said: dict[int, str] = {}
    asked: set[int] = set()
    began = time.monotonic()
    while (left := below(os.getpid(), everything)) and (gone := time.monotonic() - began) < limit:
        for p in left:
            said.setdefault(p, f'{p} {_read(p, "cmdline").replace(chr(0), " ").strip()[:100]}')
        if gone >= grace:
            _signal(left, signal.SIGKILL)
        else:
            _signal([p for p in left if p not in asked], signal.SIGTERM)
            asked.update(left)
        time.sleep(0.05)
        _collect()
    _collect()
    return list(said.values())


def stale_headless(seen: dict, agent: int, quiet: float, now: float, procs: dict | None = None) -> list[int]:
    """The headless browsers given to this process (their starter ended) at least HEADLESS_IDLE s ago, in a session
    `quiet` s without output: nobody sees or drives them. `seen` is kept between looks."""
    me = os.getpid()
    procs = table() if procs is None else procs
    mine = {(p, start) for p, (parent, state, start) in procs.items()
            if parent == me and p != agent and state not in 'ZX' and headless(p)}
    for k in set(seen) - mine:
        del seen[k]
    for k in mine:
        seen.setdefault(k, now)
    return [p for (p, _), t in seen.items() if now - t >= HEADLESS_IDLE] if quiet >= HEADLESS_IDLE else []


def watch(agent_pid, log: Path | None) -> None:
    """In the background, while the session runs: collect the ended processes given to this one, and end its stale
    headless browsers. `agent_pid()`: the session's own process, which its caller waits for."""
    def look() -> None:
        seen: dict = {}
        while True:
            time.sleep(LOOK_EVERY)
            try:
                agent = agent_pid()
                if not agent:
                    continue
                _collect(agent)
                quiet = time.time() - log.stat().st_mtime if log else 0.0
                for p in stale_headless(seen, agent, quiet, time.monotonic()):
                    _signal([p, *below(p)], signal.SIGKILL)
            except OSError:
                pass
    threading.Thread(target=look, name='reaper', daemon=True).start()


def shim_start(agent_pid, log) -> bool:
    """The slot shim's start: drop this session's mark, adopt what it leaves running, watch it."""
    os.environ.pop(KEEP_ENV, None)  # this session's mark, not its processes'
    if adopted := adopt():
        watch(agent_pid, Path(log) if log else None)
    return adopted


def shim_end(adopted: bool, marker: Path) -> int:
    """The slot shim's end: what the session left running ends with it."""
    if adopted and (left := end_below(everything=not marker.name.startswith('control'))):
        print(f'ended {len(left)} left running: {"; ".join(left)}', flush=True)  # in slotN.shim
    return 0


def gate_argv(cmd: str) -> list[str] | None:
    """The argv that runs the shell command `cmd` and ends all it started once it ends; None where it cannot."""
    return [sys.executable, '-I', str(Path(__file__).resolve()), cmd] if sys.platform.startswith('linux') else None


def session_argv(argv: list[str]) -> list[str]:
    """B1351: the argv form of `gate_argv`, for an agent session (fix, repair): `argv` itself where it cannot."""
    return [sys.executable, '-I', str(Path(__file__).resolve()), '--', *argv] if sys.platform.startswith('linux') else list(argv)


def stopping(communicate):
    """B1351: `communicate` for a process started by `session_argv`, which a time-out or stop ends with SIGTERM to
    its group, waiting for it to end what it started, before the caller's SIGKILL (which would leave those behind)."""
    def run(p, timeout):
        try:
            return communicate(p, timeout)
        except BaseException:
            try:
                if sys.platform.startswith('linux'):  # session_argv's reaper is only there
                    os.killpg(p.pid, signal.SIGTERM)
                    p.wait(timeout=15)
            except (OSError, subprocess.TimeoutExpired):
                pass
            raise
    return run


def shell_args(cmd: str) -> dict:
    """B1368: Popen's `args` and `shell` for a project's shell command that ends all it started once it ends."""
    argv = gate_argv(cmd)
    return {'args': argv, 'shell': False} if argv else {'args': cmd, 'shell': True}


def end_group(p: subprocess.Popen, wait: float = 15) -> None:
    """B1368: end `p`, started in a session of its own by `shell_args` or `session_argv`: SIGTERM to its group, so
    the reaper ends what it started, then SIGKILL to what is left of the group."""
    if not sys.platform.startswith('linux'):
        return
    for sig in (signal.SIGTERM, signal.SIGKILL):  # os.killpg is POSIX only: guarded by the enclosing test
        try:
            if sys.platform != 'win32':
                os.killpg(p.pid, sig)
            if sig == signal.SIGTERM:
                p.wait(wait)  # positional: exit_hook.Left's wait takes no keyword
        except (OSError, subprocess.TimeoutExpired):
            pass


def main(cmd: str | list[str]) -> int:
    """Run `cmd` in a shell (an argv list as it is), then end what it left. A SIGTERM ends it all at once. Its exit code."""
    ended, waiting = [], [True]

    def stop(sig, _frame) -> None:
        ended.append(sig)
        if waiting:  # B1344: only the first cuts the wait short; a queue asks again each second, during the cleanup
            waiting.clear()
            raise InterruptedError
    adopt()
    p = None
    try:
        for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(s, stop)
        p = subprocess.Popen(cmd, shell=isinstance(cmd, str))
        p.wait()  # blocking: a poll loop here spends CPU, and a hung gate must look idle (B1097)
        waiting.clear()
    except InterruptedError:
        pass
    left = end_below(grace=STOP_GRACE if ended else GRACE)
    if left and not ended:
        print(f'(ended {len(left)} process{"es" if len(left) > 1 else ""} the command left running: '
              f'{"; ".join(left[:5])})', file=sys.stderr, flush=True)  # B1368: stderr, so an agent's answer on stdout stays its own
    if ended and (p is None or p.returncode is None or p.returncode < 0):
        return 128 + ended[0]
    return p.returncode if p.returncode >= 0 else 128 - p.returncode


if __name__ == '__main__':
    code = main(sys.argv[2:] if sys.argv[1] == '--' else sys.argv[1])
    sys.stdout.flush()
    os._exit(code)  # B1344: finalizing restores SIG_DFL, and a repeated SIGTERM then would kill it as -15
