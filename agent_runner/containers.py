"""B1248a: containers a slot starts get the slot's limits, and Pause holds them.

A container's processes run under the container engine's daemon (system.slice), not in the slot's scope: a slot's
plain `docker run … cargo test` escaped its memory cap and kept building while the run was paused. So a slot, fix,
repair or gate session finds `docker` and `podman` shims first on its PATH (`env`). On `run` and `create` the shim
adds --cpus, --memory and --memory-swap (equal to --memory, so no swap) within the slot's share unless the command
sets them, and labels naming the run and the slot; everything else passes through untouched. Pause runs `pause`
on the run's labelled running containers, Go on unpauses only those (`resume`), and stop --force and a slot's end
stop them (`stop`). No docker or podman on PATH: nothing changes.

This file is also the shims' program (`python3 containers.py wrap docker ARGS…`), so it imports only the standard
library at the top."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess as sp
import sys

ENGINES = ('docker', 'podman')
LABEL_RUN, LABEL_SLOT = 'agent-runner.run', 'agent-runner.slot'
E_SHIMS, E_CPUS, E_MEM, E_RUN, E_SLOT = ('AGENT_RUNNER_CONTAINER_SHIMS', 'AGENT_RUNNER_CONTAINER_CPUS',
                                         'AGENT_RUNNER_CONTAINER_MEMORY', 'AGENT_RUNNER_CONTAINER_RUN',
                                         'AGENT_RUNNER_CONTAINER_SLOT')
# global options that take a value, before the subcommand (docker and podman)
_GLOBAL_VAL = {'-H', '--host', '-c', '--context', '--config', '-l', '--log-level', '--tlscacert', '--tlscert',
               '--tlskey', '--url', '--connection', '--root', '--runroot', '--storage-driver', '--cgroup-manager',
               '--events-backend', '--network-cmd-path', '--runtime', '--tmpdir', '--identity', '--module'}
PAUSED: dict[str, list[str]] = {}  # engine -> the container ids this run paused, so Go on unpauses only those
TIMEOUT = 30
STATE: str | None = None  # F861: where PAUSED is kept across a run restart (None: the run's notes folder)
# F861: options of `run`/`create` that take no value; any other option takes the next word unless it has `=`
_RUN_BOOL = {'-d', '--detach', '-i', '--interactive', '-t', '--tty', '--rm', '--privileged', '--init', '-P',
             '--publish-all', '--read-only', '--no-healthcheck', '--oom-kill-disable', '--disable-content-trust',
             '-q', '--quiet', '--help', '--replace', '--tls-verify', '--sig-proxy', '--use-api-socket',
             '--no-hosts', '--http-proxy', '--env-host', '--rootfs', '--systemd', '--read-only-tmpfs'}


def _opts_end(rest: list[str]) -> int:
    """The index of the image name in a `run`/`create`'s words (len: none): options stop there."""
    i = 0
    while i < len(rest):
        a = rest[i]
        if a == '--':
            return i + 1
        if not a.startswith('-') or a == '-':
            return i
        if '=' in a or a in _RUN_BOOL or (not a.startswith('--') and len(a) > 2 and set(a[1:]) <= set('dit')):
            i += 1
        elif not a.startswith('--') and len(a) > 2:  # -m4g
            i += 1
        else:
            i += 2
    return len(rest)


def state_path() -> str | None:
    if STATE is not None:
        return STATE or None
    try:
        from agent_runner.state import C
        return str(C.notes('containers-paused.json'))
    except Exception:  # noqa: BLE001  (no config: a test)
        return None


def _load() -> None:
    """Adds the ids a run before a restart paused (kept in `state_path`) to PAUSED."""
    p = state_path()
    if not p:
        return
    try:
        import json
        with open(p, encoding='utf-8') as h:
            for eng, ids in (json.load(h) or {}).items():
                have = PAUSED.setdefault(eng, [])
                have += [i for i in ids if isinstance(i, str) and i not in have]
    except (OSError, ValueError, AttributeError):
        pass


def _save() -> None:
    p = state_path()
    if not p:
        return
    try:
        import json
        keep = {e: ids for e, ids in PAUSED.items() if ids}
        if not keep:
            if os.path.exists(p):
                os.remove(p)
            return
        with open(p + '.tmp', 'w', encoding='utf-8') as h:
            json.dump(keep, h)
        os.replace(p + '.tmp', p)
    except OSError:
        pass


def real(engine: str, path: str | None = None, shims: str | None = None) -> str | None:
    """The engine's binary on PATH, the shims' folder left out."""
    path = os.environ.get('PATH', '') if path is None else path
    shims = os.environ.get(E_SHIMS, '') if shims is None else shims
    dirs = [d for d in path.split(os.pathsep) if d and (not shims or os.path.abspath(d) != os.path.abspath(shims))]
    for d in dirs:  # B1286: skip every containers.py shim, whatever E_SHIMS says, so nothing execs a shim
        exe = shutil.which(engine, path=d)
        if exe and not is_shim(exe):
            return exe
    return None


def is_shim(exe: str) -> bool:
    """True when `exe` is a shim `shims` wrote (any copy of this file's `wrap`), or this file itself."""
    try:
        if os.path.realpath(exe) == os.path.realpath(__file__):
            return True
        with open(exe, 'rb') as h:
            head = h.read(4096)
    except OSError:
        return False
    return head.startswith(b'#!') and b'containers.py' in head and b' wrap ' in head


def _sub_at(args: list[str]) -> int:
    """The index of the subcommand in `args` (-1: none)."""
    i = 0
    while i < len(args):
        a = args[i]
        if not a.startswith('-'):
            return i
        i += 2 if a in _GLOBAL_VAL else 1
    return -1


def _has(opts: list[str], *names: str) -> str | None:
    """The value given for any of `names` in `opts` ('' when the flag is there with no value), None when absent."""
    for i, a in enumerate(opts):
        if a == '--':
            break
        for n in names:
            if a == n:
                return opts[i + 1] if i + 1 < len(opts) else ''
            if n.startswith('--') and a.startswith(n + '='):
                return a[len(n) + 1:]
            if not n.startswith('--') and a.startswith(n) and len(a) > len(n):  # -m4g
                return a[len(n):].lstrip('=')
    return None


def add_flags(args: list[str], cpus: str = '', memory: str = '', run: str = '', slot: str = '') -> list[str]:
    """`args` (without the engine) with the slot's limits and labels added to a `run` or `create`; others as
    they are. Flags the command sets itself are kept; --memory-swap follows the memory used."""
    at = _sub_at(args)
    if at < 0:
        return list(args)
    end = at + 1
    if args[at] == 'container' and end < len(args) and args[end] in ('run', 'create'):
        end += 1
    elif args[at] not in ('run', 'create'):
        return list(args)
    words = args[end:]
    cut = _opts_end(words)
    rest, tail = words[:cut], words[cut:]
    extra: list[str] = []
    if cpus and _has(rest, '--cpus') is None:
        extra.append(f'--cpus={cpus}')
    mem = _has(rest, '-m', '--memory')
    if mem is None and memory:
        extra.append(f'--memory={memory}')
        mem = memory
    if mem and _has(rest, '--memory-swap') is None:
        extra.append(f'--memory-swap={mem}')
    if run:
        extra += ['--label', f'{LABEL_RUN}={run}']
    if slot:
        extra += ['--label', f'{LABEL_SLOT}={slot}']
    return [*args[:end], *extra, *rest, *tail]


def wrap(engine: str, args: list[str]) -> int:
    """The shim: the real engine run with `add_flags`. No real engine: says so, as a shell would."""
    exe = real(engine)
    if exe and is_shim(exe):  # B1286: loop guard; never exec a shim (it would exec us again, for ever)
        print(f'{engine}: refusing to run a container shim as the real engine: {exe}', file=sys.stderr)
        return 126
    if not exe:
        print(f'{engine}: command not found', file=sys.stderr)
        return 127
    e = os.environ
    argv = [exe, *add_flags(args, e.get(E_CPUS, ''), e.get(E_MEM, ''), e.get(E_RUN, ''), e.get(E_SLOT, ''))]
    try:
        os.execv(exe, argv)
    except OSError as err:
        print(f'{engine}: {err}', file=sys.stderr)
        return 126
    return 0


def shims(folder: str) -> str:
    """Writes the `docker` and `podman` shims in `folder`; the folder."""
    os.makedirs(folder, exist_ok=True)
    me = os.path.abspath(__file__)
    for eng in ENGINES:
        f = os.path.join(folder, eng)
        body = f'#!/bin/sh\nexec {shlex_q(sys.executable or "python3")} {shlex_q(me)} wrap {eng} "$@"\n'
        try:
            if not os.path.exists(f) or open(f, encoding='utf-8').read() != body:
                with open(f + '.tmp', 'w', encoding='utf-8') as h:
                    h.write(body)
                os.chmod(f + '.tmp', 0o755)
                os.replace(f + '.tmp', f)
        except OSError:
            pass
    return folder


def shlex_q(s: str) -> str:
    import shlex
    return shlex.quote(s)


def run_id(root: str) -> str:
    """The run's label value: stable for a project's main checkout, so a restarted run still finds its containers."""
    return hashlib.sha1(os.path.abspath(root).encode()).hexdigest()[:12]


def limits(slots: int, memory_max: int | None) -> tuple[str, str]:
    """(--cpus, --memory) for one slot's share: the cores split between the slots, and its memory cap in bytes."""
    n = os.cpu_count() or 1
    cpus = max(0.1, round(n / max(1, slots), 2))  # never more than the slot's share, even with more slots than cores
    return (f'{cpus:g}', str(int(memory_max)) if memory_max else '')


def env(slot, folder: str, run: str, slots: int, memory_max: int | None, path: str | None = None) -> list[str]:
    """The NAME=value entries that put the shims in front of a session's PATH, with its limits and labels.
    [] off POSIX or when neither engine is on PATH."""
    path = os.environ.get('PATH', '') if path is None else path
    if os.name == 'nt' or not any(real(e, path, folder) for e in ENGINES):
        return []
    shims(folder)
    cpus, mem = limits(slots, memory_max)
    return [f'PATH={folder}{os.pathsep}{path}', f'{E_SHIMS}={folder}', f'{E_CPUS}={cpus}', f'{E_MEM}={mem}',
            f'{E_RUN}={run}', f'{E_SLOT}={slot}']


def _call(argv: list[str]) -> str:
    try:
        r = sp.run(argv, capture_output=True, text=True, timeout=TIMEOUT, stdin=sp.DEVNULL)
        return r.stdout if r.returncode == 0 else ''
    except (OSError, sp.SubprocessError):
        return ''


def _ids(exe: str, run: str, slot=None, running: bool = True) -> list[str]:
    argv = [exe, 'ps', '-q', '--filter', f'label={LABEL_RUN}={run}']
    if slot is not None:
        argv += ['--filter', f'label={LABEL_SLOT}={slot}']
    if running:
        argv += ['--filter', 'status=running']
    return [ln.strip() for ln in _call(argv).splitlines() if ln.strip()]


def pause(run: str) -> list[str]:
    """Pause the run's labelled running containers; the ids newly paused."""
    done = []
    _load()
    for eng in ENGINES:
        if not (exe := real(eng)) or not run:
            continue
        ids = [i for i in _ids(exe, run) if i not in PAUSED.get(eng, [])]
        if ids:
            _call([exe, 'pause', *ids])
            PAUSED.setdefault(eng, []).extend(ids)
            done += ids
    _save()
    return done


def resume() -> list[str]:
    """Unpause only the containers `pause` paused; their ids."""
    done = []
    _load()
    for eng, ids in list(PAUSED.items()):
        if ids and (exe := real(eng)):
            _call([exe, 'unpause', *ids])
            done += ids
            PAUSED.pop(eng, None)  # an engine gone from PATH keeps its list for a later look
    _save()
    return done


def stop(run: str, slot=None) -> list[str]:
    """Stop the run's labelled containers (one slot's, when given); their ids. A paused one is unpaused first."""
    done = []
    _load()
    for eng in ENGINES:
        if not (exe := real(eng)) or not run:
            continue
        if ids := _ids(exe, run, slot, running=False):
            held = [i for i in ids if i in PAUSED.get(eng, [])]
            if held:
                _call([exe, 'unpause', *held])
                PAUSED[eng] = [i for i in PAUSED[eng] if i not in held]
            _call([exe, 'stop', '-t', '5', *ids])
            done += ids
    _save()
    return done


# --- the run's side: what slots.py, the loop and stop now call (they import agent_runner) ---

def run_label() -> str:
    try:
        from agent_runner.state import C
        return run_id(str(C.notes('')))
    except Exception:  # noqa: BLE001  (no config: a test)
        return ''


def session_env(slot, slots: int) -> list[str]:
    """`env` for a session of this run: slot `slot` (or 'merge' for a gate, fix or repair session)."""
    try:
        from agent_runner import plat
        from agent_runner.state import C
        share = float(C.run.get('slot_memory_share', 0.5) or 0)
        cap = plat.slot_memory_max(share) if share else None
        return env(slot, str(C.notes('container-shims')), run_label(), slots, cap)
    except Exception:  # noqa: BLE001  (no config: a test)
        return []


def pause_run() -> list[str]:
    return pause(run_label()) if run_label() else []


def stop_run(slot=None) -> list[str]:
    return stop(run_label(), slot) if run_label() else []


if __name__ == '__main__' and len(sys.argv) >= 3 and sys.argv[1] == 'wrap':
    sys.exit(wrap(sys.argv[2], sys.argv[3:]))
