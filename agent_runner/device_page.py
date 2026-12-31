"""F407: the start command of a device's web page: started detached, stopped, and whether it is running.

`start` leaves a keeper (`keep`), a process of its own that runs the command in a process group of the command's own,
and holds `lock` in the command's folder for as long as any of that group is left. So the lock, not a pid, says it is
running, whichever run or session asks, and `stop` asks the keeper (the file `stop`): it ends the group it started
itself, never one found by a pid on disk. Only when a keeper was killed is the group reached by the pid in run.json,
and then only when that process is proven to be the one it started (`_orphan`).

A folder holds lock, stop, run.json and log, all of one device's command. This module knows no device and no secret:
devices.py says which command, has one caller at a time, and hides stored secrets in what `tail` gives.
"""
from __future__ import annotations

import contextlib
import json
import os
import signal
import subprocess as sp
import sys
import time
from pathlib import Path

from agent_runner import plat

TICK = 0.2        # s between a keeper's looks
TERM = 4          # s a group has to end by itself before it is killed
UP = 7            # s a keeper may take to start the command
SETTLE = 1        # s a command must live for its start to have worked
LOG_MAX, LOG_KEEP = 1 << 20, 1 << 16  # bytes the log may have, and what is kept of a longer one
KEEPER = ('import sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path; from agent_runner import device_page; '
          'device_page.keep(Path(sys.argv[2]))')


def _record(d: Path) -> dict:
    try:
        r = json.loads((d / 'run.json').read_text(encoding='utf-8'))
        return r if isinstance(r, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(d: Path, rec: dict) -> None:
    tmp = d / 'run.json.new'
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f:
        json.dump(rec, f)
    os.replace(tmp, d / 'run.json')


def _boot() -> str:
    """This boot of the machine ('' where the OS doesn't say): a pid and its start time name a process of one boot."""
    try:
        return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    except OSError:
        return ''


def _held(d: Path) -> bool:
    """A keeper has the lock. Another look at it holds it for an instant, so one refusal is not believed."""
    if not (d / 'lock').exists():
        return False
    for _ in range(4):
        if f := plat.lock(d / 'lock'):
            f.close()
            return False
        time.sleep(0.02)
    return True


def _orphan(rec: dict) -> int:
    """The pid of a command whose keeper was killed, when it is surely that command; else 0."""
    pid, start = rec.get('pid'), rec.get('start')
    if 'end' in rec or not pid or not start or rec.get('boot') != _boot():
        return 0
    if plat.alive(pid):
        return pid if plat.started(pid) == start else 0
    return pid if _marked(pid, rec.get('mark') or '') else 0


MARK = 'AGENT_RUNNER_PAGE_MARK'  # in the command's environment: one start's own random word


def _marked(pgid: int, mark: str) -> bool:
    """Some process left in group `pgid`, whose leader is gone, has the mark: the group is that start's (a group id is
    not used again while the group has a process)."""
    for p in Path('/proc').iterdir() if mark else ():
        with contextlib.suppress(OSError, ValueError, IndexError):
            if p.name.isdigit() and int((p / 'stat').read_text().rsplit(')', 1)[1].split()[2]) == pgid \
                    and f'{MARK}={mark}'.encode() in (p / 'environ').read_bytes().split(b'\0'):
                return True
    return False


def state(d: Path) -> str:
    """'running', 'stopped' or 'failed'."""
    if _held(d) or _orphan(rec := _record(d)):
        return 'running'
    if not rec or rec.get('stopped') or rec.get('end') == 0:
        return 'stopped'
    # no end: the keeper was killed, or the machine went down, which is no failure of the command's
    return 'failed' if 'end' in rec or rec.get('boot') == _boot() else 'stopped'


def tail(d: Path) -> bytes:
    """The end of what the command printed, whole lines. Raw: the caller hides secrets in it."""
    try:
        with open(d / 'log', 'rb') as f:
            size = f.seek(0, os.SEEK_END)
            f.seek(max(0, size - LOG_KEEP))
            data = f.read()
    except OSError:
        return b''
    return data if size <= LOG_KEEP else data.partition(b'\n')[2]


# --- start and stop ------------------------------------------------------------------------------------------------

def _lab_rev(cmd: str) -> str:
    """B1189: agent-lab's checkout commit when `cmd` runs the lab (agent-lab, or python -m lab); else ''."""
    if 'agent-lab' not in cmd and '-m lab' not in cmd:
        return ''
    from agent_runner import web_lab
    return web_lab.lab_rev()


def lab_stale(d: Path) -> bool:
    """B1189: a running page command that is the lab, started on another agent-lab commit than the checkout's now.
    B1198: one started before its commit was kept (no lab_rev) counts as old, and so does one whose command left
    its group (strays) though the page reads as not running."""
    rec = _record(d)
    now = _lab_rev(rec.get('cmd', ''))
    if not now or now == rec.get('lab_rev'):
        return False
    return state(d) == 'running' or bool(strays(d))


def restart_stale_labs(pages: Path) -> int:
    """B1189: restart each device page under `pages` running the lab on an old agent-lab commit; the number done."""
    n = 0
    for d in sorted(pages.iterdir()) if pages.is_dir() else ():
        if d.is_dir() and lab_stale(d):
            rec = _record(d)
            from agent_runner import web_lab
            web_lab.upgrade()
            stop(d)
            try:
                start(d, rec['cmd'], Path(rec.get('cwd') or Path.home()))
                n += 1
            except OSError:
                pass
    return n


def start(d: Path, cmd: str, cwd: Path) -> bool:
    """Start `cmd`, once: False when it is running already. Raises OSError when the keeper does not come up."""
    if state(d) == 'running':
        return False
    (d / 'stop').unlink(missing_ok=True)
    (d / 'log').unlink(missing_ok=True)
    _write(d, {'cmd': cmd, 'cwd': str(cwd), 'boot': _boot(), 'mark': os.urandom(8).hex(), 'lab_rev': _lab_rev(cmd)})
    p = plat.spawn_detached([*plat.service_scope(), sys.executable, '-c', KEEPER,
                             str(Path(__file__).resolve().parents[1]), str(d)], cwd=Path.home())
    end = time.monotonic() + UP
    while not {'pid', 'end'} & _record(d).keys():
        if time.monotonic() > end or p.poll() is not None:
            if {'pid', 'end'} & _record(d).keys():
                break
            (d / 'stop').touch()  # a late keeper starts nothing
            _write(d, {**_record(d), 'stopped': True, 'end': 0})
            raise OSError('the keeper did not start')
        time.sleep(0.05)
    return True


def settled(d: Path) -> str:
    """The state just after a start, once a command that ends at once has ended."""
    end = time.monotonic() + SETTLE
    while (s := state(d)) == 'running' and time.monotonic() < end:
        time.sleep(0.05)
    return s


def _group(pid: int) -> bool:
    """Some process of the group `pid` led is left."""
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return plat.WINDOWS or not Path('/proc').is_dir() or _live_in_group(pid)


def _live_in_group(pgid: int) -> bool:
    """B1316: a process of group `pgid` that has not ended. An ended one given to a subreaper that has not collected
    it yet (a slot shim, a merge gate) still answers killpg, so the group would never read as gone."""
    for p in Path('/proc').iterdir():
        with contextlib.suppress(OSError, ValueError, IndexError):
            if p.name.isdigit():
                v = (p / 'stat').read_text().rsplit(')', 1)[1].split()
                if int(v[2]) == pgid and v[0] not in 'ZX':
                    return True
    return False


def _end(pid: int, left) -> None:
    """End a command's group: asked to, then killed. `left()`: whether some of it is left."""
    if plat.WINDOWS:
        return plat.terminate(pid)
    for sig, wait in ((signal.SIGTERM, TERM), (signal.SIGKILL, 2)):
        if not left():
            return
        with contextlib.suppress(OSError):
            os.killpg(pid, sig)
        end = time.monotonic() + wait
        while left() and time.monotonic() < end:
            time.sleep(0.05)


def strays(d: Path) -> list[int]:
    """B1198: processes an earlier start's command left outside its group (a lab that restarts itself in a session of
    its own), found by that start's mark in their environment; the page reads as not running while they go on. Only
    once its keeper wrote that the command ended, in this boot: else the pid and its start time say what is ours."""
    rec = _record(d)
    mark = rec.get('mark') or '' if 'end' in rec and rec.get('boot') == _boot() else ''
    found = []
    for p in Path('/proc').iterdir() if mark and not plat.WINDOWS else ():
        with contextlib.suppress(OSError, ValueError):
            if p.name.isdigit() and int(p.name) != os.getpid() \
                    and f'{MARK}={mark}'.encode() in (p / 'environ').read_bytes().split(b'\0'):
                found.append(int(p.name))
    return found


def _end_strays(d: Path) -> None:
    pids = strays(d)
    for sig, wait in ((signal.SIGTERM, TERM), (signal.SIGKILL, 2)):
        if not (pids := [p for p in pids if plat.alive(p)]):
            return
        for p in pids:
            with contextlib.suppress(OSError):
                if plat.WINDOWS:
                    plat.terminate(p)
                else:
                    os.kill(p, sig)
        end = time.monotonic() + wait
        while any(plat.alive(p) for p in pids) and time.monotonic() < end:
            time.sleep(0.05)


def stop(d: Path) -> bool:
    """Stop the command; False when it is still running. B1198: what it left outside its group is ended too."""
    if not d.is_dir():
        return True
    _stop_kept(d)
    _end_strays(d)
    return state(d) != 'running'


def _stop_kept(d: Path) -> None:
    if _held(d):
        (d / 'stop').touch()
        end = time.monotonic() + TERM + 4
        while _held(d) and time.monotonic() < end:
            time.sleep(0.05)
    elif pid := _orphan(rec := _record(d)):
        _end(pid, lambda: _group(pid))
        if not _group(pid):
            _write(d, {**rec, 'end': 0, 'stopped': True})


# --- the keeper ------------------------------------------------------------------------------------------------------

def _env() -> dict:
    """The command's environment: none of a run's, a slot's or a session's markers, but a no-push policy stays."""
    return {k: v for k, v in os.environ.items() if k == 'AGENT_RUNNER_NO_PUSH'
            or not k.startswith(('AGENT_RUNNER', 'AGENT_SLOT', 'CLAUDECODE', 'CLAUDE_CODE_'))}


def _trim(log: Path) -> None:
    with contextlib.suppress(OSError):
        if log.stat().st_size > LOG_MAX:
            with open(log, 'r+b') as f:  # the command appends, so it goes on at the new end
                f.seek(-LOG_KEEP, os.SEEK_END)
                data = f.read().partition(b'\n')[2]  # whole lines, or half a secret would not be hidden
                f.seek(0)
                f.truncate()
                f.write(data)


def keep(d: Path) -> None:
    """The keeper: run the folder's command until its group is gone, or a stop is asked for."""
    asked: list[int] = []
    for s in ('SIGHUP', 'SIGINT'):
        if hasattr(signal, s):
            signal.signal(getattr(signal, s), signal.SIG_IGN)
    signal.signal(signal.SIGTERM, lambda *_: asked.append(1))
    end = time.monotonic() + 2
    while not (held := plat.lock(d / 'lock')):
        if time.monotonic() > end:
            return
        time.sleep(0.02)
    rec, log = _record(d), d / 'log'
    if (d / 'stop').exists() or 'cmd' not in rec:
        return
    out = open(os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), 'ab', buffering=0)
    argv = rec['cmd'] if plat.WINDOWS else ['/bin/sh', '-c', rec['cmd']]
    kw = {'creationflags': plat.CREATE_NO_WINDOW | plat.CREATE_NEW_PROCESS_GROUP, 'shell': True} if plat.WINDOWS \
        else {'start_new_session': True, 'preexec_fn': _plain_signals}
    try:
        p = sp.Popen(argv, cwd=rec['cwd'], stdin=sp.DEVNULL, stdout=out, stderr=out, env={**_env(), MARK: rec['mark']}, **kw)
    except OSError as e:
        out.write(f'{e.strerror or type(e).__name__}\n'.encode())
        _write(d, {**rec, 'end': 127})
        return
    rec.update(pid=p.pid, start=plat.started(p.pid), boot=_boot())
    _write(d, rec)

    def left() -> bool:
        return p.poll() is None or (not plat.WINDOWS and _group(p.pid))
    while left():
        if asked or (d / 'stop').exists():
            asked.append(1)
            _end(p.pid, left)  # what it cannot end goes on, kept, and is ended again at the next look
        _trim(log)
        time.sleep(TICK)
    _write(d, {**rec, 'end': p.returncode, 'stopped': bool(asked)})
    held.close()


def _plain_signals() -> None:
    """The command takes the signals its keeper ignores."""
    signal.signal(signal.SIGHUP, signal.SIG_DFL)
    signal.signal(signal.SIGINT, signal.SIG_DFL)


# --- F871c: the slot advice's button (Devices card, health overview) and its Not now
import html as _html
import re as _re

QUIET_FOR = 7 * 24 * 3600  # s Not now keeps one piece of advice quiet
_SLOTS_FIX = _re.compile(r'set slots on (?P<project>.+?) to (?P<n>\d+)$')


def _quiet_file(folder: Path) -> Path:
    return Path(folder) / 'advice_quiet.json'


def not_now(folder: Path, said: str, now: float | None = None) -> None:
    """Keep this advice (its words) quiet for a week."""
    f = _quiet_file(folder)
    try:
        seen = json.loads(f.read_text())
    except (OSError, ValueError):
        seen = {}
    t = time.time() if now is None else now
    seen = {k: v for k, v in seen.items() if v > t}
    seen[said] = t + QUIET_FOR
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(seen))


def is_quiet(folder: Path, said: str, now: float | None = None) -> bool:
    try:
        until = json.loads(_quiet_file(folder).read_text()).get(said, 0)
    except (OSError, ValueError, AttributeError):
        return False
    return until > (time.time() if now is None else now)


def advice_button(advice: dict, by_hand: set | frozenset = frozenset(), folder: Path | None = None,
                  now: float | None = None) -> dict | None:
    """vitals.slot_advice()'s line as a button: {'label', 'act': the /act body, 'ask': the question when the person
    set that project's slots by hand, 'said'}. None when there is nothing to do or it is kept quiet (Not now).
    Nothing here changes a value: the tap sends the act, and a value set by hand is asked about first."""
    said = (advice or {}).get('said') or ''
    if (advice or {}).get('level') != 'short' or not said:
        return None
    if folder is not None and is_quiet(folder, said, now):
        return None
    m = _SLOTS_FIX.search(said)
    if not m:
        return None
    project, n = m['project'], int(m['n'])
    b = {'label': f'Use {n} slot{"" if n == 1 else "s"} on {project}',
         'act': {'project': project, 'name': 'slots', 'arg': str(n)}, 'ask': '', 'said': said}
    if project in by_hand:
        b['ask'] = f'You set the slots on {project} by hand. Use {n} instead?'
    return b


def advice_html(b: dict | None) -> str:
    """The button and Not now, for the Devices card and the health overview; the page posts data-act to /act."""
    if not b:
        return ''
    e = _html.escape
    return (f'<div class="advice"><span>{e(b["said"])}</span> '
            f'<button data-act=\'{e(json.dumps(b["act"]))}\' data-ask="{e(b["ask"])}">{e(b["label"])}</button> '
            f'<button data-not-now="{e(b["said"])}">Not now</button></div>')


# --- F885: the advice for this machine, as Home's /vitals/device carries it
def slots_by_hand(root: Path) -> bool:
    """The project's runner.toml or runner.local.toml sets [run] slots: a value the person chose."""
    for name in ('runner.local.toml', 'runner.toml'):
        try:
            if any(line.split('=', 1)[0].strip() == 'slots' for line in (Path(root) / name).read_text().splitlines()):
                return True
        except OSError:
            continue
    return False


def advice_dir(d: Path | None = None) -> Path:
    """Where Not now keeps this machine's quiet advice: beside machine_budget's notes, not among them (its
    live_counts() reads and removes every *.json there)."""
    from agent_runner import machine_budget as MB
    return (d or MB.budget_dir()) / 'advice'


def machine_advice(named: dict, host: str = 'this machine', d: Path | None = None,
                   now: float | None = None) -> dict | None:
    """advice_button() for this machine from machine_budget's records and live slots. `named` maps a run's root
    (as the records name it) to its project key, so the act reaches Home's /act; Not now lives in the same folder."""
    from agent_runner import machine_budget as MB
    from agent_runner import vitals
    d = d or MB.budget_dir()
    key = lambda p: named.get(p, p)  # noqa: E731
    held = [{**r, 'project': key(r['project'])} if r.get('project') else r for r in MB.held(d=d, now=now)]
    live = {key(p): n for p, n in MB.live_counts(d, now).items()}
    by_hand = {key(p) for p in named if slots_by_hand(Path(p))}
    return advice_button(vitals.slot_advice(held, live, host), by_hand, advice_dir(d), now)
