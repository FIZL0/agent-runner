"""F908: the waste watcher. Runner Home looks over the whole machine for what no run or session needs any more,
and ends it: the net under B1314's reaper (`reaper.py`) for what gets past it (a killed reaper, an older version, a
repair session).

A finding is {id, kind, what, size, since, act}: a process whose starter is gone (its parent is init or
systemd --user), with what is below it. It is ended only when it is provably agent-runner's, nothing protects it,
and it was seen so on two looks at least SECOND_LOOK s apart with the same start time. In doubt it is reported.

`[home] waste` in the device's runner.toml (~/.config/agent-runner/runner.toml): "end" (default), "report" or "off".
"""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import sys
import tempfile
import time
from pathlib import Path

from agent_runner import reaper

EVERY = 60.0            # s between Home's looks
SECOND_LOOK = 600.0     # s a finding must stay so before it is ended
GRACE = 3.0             # s between SIGTERM and SIGKILL
MODES = ('end', 'report', 'off')
LOG = 'waste.jsonl'
FOLDER = re.compile(r'/(?:[^\0\s]*?/)?(?:gates/gate\d+|repair|agent-runner-test-[^/\0\s]*)(?=[/\0\s]|$)')  # a gate, repair, merge or test folder, in full
SID_ENV = 'CLAUDE_CODE_SESSION_ID='
DATA_DIR = re.compile(r'--user-data-dir=([^\0]+)')


def _read(proc: Path, pid: int, name: str) -> str:
    try:
        return (proc / str(pid) / name).read_bytes().decode(errors='replace')
    except OSError:
        return ''


def _cwd(proc: Path, pid: int) -> str:
    try:
        return os.readlink(proc / str(pid) / 'cwd')
    except OSError:
        return ''


def mode() -> str:
    """`[home] waste` from the device's runner.toml; "end" when unset or unreadable."""
    try:
        from agent_runner.config import device_file
        import tomllib
        f = device_file()
        v = tomllib.loads(f.read_text(encoding='utf-8')).get('home', {}).get('waste', 'end') if f else 'end'
    except Exception:  # noqa: BLE001 - a bad file keeps the default
        v = 'end'
    return v if v in MODES else 'end'


def table(proc: Path) -> dict[int, dict]:
    """Every process of this user: pid -> {parent, state, start, uid}."""
    out = {}
    try:
        entries = [d for d in proc.iterdir() if d.name.isdigit()]
    except OSError:
        return out
    for d in entries:
        try:
            v = (d / 'stat').read_text(errors='replace').rsplit(')', 1)[1].split()
            out[int(d.name)] = {'parent': int(v[1]), 'state': v[0], 'start': v[19], 'uid': d.stat().st_uid,
                                'rss': int(v[21])}
        except (OSError, IndexError, ValueError):
            pass
    return out


def is_init(proc: Path, pid: int) -> bool:
    """Is `pid` init or this user's systemd --user (what an orphan is handed to)?"""
    if pid == 1:
        return True
    cmd = _read(proc, pid, 'cmdline').split('\0')
    return bool(cmd) and cmd[0].endswith('systemd') and '--user' in cmd


def kids_of(procs: dict) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {}
    for p, v in procs.items():
        out.setdefault(v['parent'], []).append(p)
    return out


def subtree(root: int, kids: dict, procs: dict) -> list[int]:
    out, todo = [], [root]
    while todo:
        p = todo.pop()
        if procs.get(p, {}).get('state', 'Z') in 'ZX':
            continue
        out.append(p)
        todo += kids.get(p, [])
    return out


def sids(proc: Path, pid: int) -> set[str]:
    return {e[len(SID_ENV):] for e in _read(proc, pid, 'environ').split('\0') if e.startswith(SID_ENV) and e[len(SID_ENV):]}


def temp_roots() -> list[str]:
    if sys.platform.startswith('linux'):
        return sorted({str(Path(t).resolve()) for t in (tempfile.gettempdir(), '/tmp', '/var/tmp') if Path(t).is_dir()})
    return [str(Path(tempfile.gettempdir()).resolve())]


def throwaway_profile(cmd: str, roots: list[str]) -> str:
    """The temp --user-data-dir of a headless browser's command, or ''."""
    if '--headless' not in cmd:
        return ''
    m = DATA_DIR.search(cmd)
    if not m:
        return ''
    d = os.path.normpath(m.group(1))
    if ' ' in d and not os.path.isdir(d):
        # Chromium rewrites its command line as one string, spaces for NULs: the longest existing folder
        parts = d.split(' ')
        d = next((c for c in (' '.join(parts[:i]) for i in range(len(parts), 0, -1)) if os.path.isdir(c)), parts[0])
    return d if any(d.startswith(r + '/') for r in roots) else ''


def guarded(proc: Path, pid: int, cmd: str, by_folder: bool) -> str:
    """Why `pid` is never ended, or ''. A page-only from a gate or repair folder is a leftover, not the person's."""
    if _read(proc, pid, 'comm').startswith('tmux'):
        return 'tmux'
    cg = _read(proc, pid, 'cgroup')
    if re.search(r'docker|containerd|libpod|podman|machine\.slice', cg):
        return 'a container'
    unit = cg.strip().rsplit('/', 1)[-1]
    if unit.endswith('.service') and not unit.startswith('agent-runner'):
        return 'a systemd service'
    m = reaper.RUNNER.search(cmd)
    if m and '\0page-only' not in m.group(0):
        return 'a run or Home'
    if m and not by_folder:
        return 'a page of a real checkout'
    if by_folder:  # its runner argv or KEEP_ENV says "the person's" but its folder says otherwise; a window still counts
        maps = _read(proc, pid, 'maps')
        if not reaper.headless(pid) and ('libwayland-client' in maps or 'libX11.so' in maps):
            return 'a window'
        return ''
    if reaper.persons(pid):
        return 'the person\'s'
    return ''


def look(proc: Path = Path('/proc'), live: set[str] | None = None, full: bool = True, uid: int | None = None,
         roots: list[str] | None = None) -> list[dict]:
    """The findings now (no `act` decided yet beyond 'keep' and 'end?'). `live`: the live agents' session ids."""
    if live is None:
        from agent_runner.vitals import live_now
        live, full = live_now(proc)
        live = live or set()
    if uid is None and sys.platform.startswith('linux'):
        uid = os.getuid()
    roots = temp_roots() if roots is None else roots
    procs = table(proc)
    mine = {p: v for p, v in procs.items() if v['uid'] == uid}
    kids = kids_of(mine)
    inits = {p for p in {v['parent'] for v in mine.values()} if is_init(proc, p)}
    orphans = [p for p, v in mine.items() if v['parent'] in inits and v['state'] not in 'ZX' and p not in inits]
    # folders of a live gate: named by a process whose starter lives
    live_folders = set()
    for p, v in mine.items():
        if v['parent'] in inits or p in inits:
            continue
        for s in (_read(proc, p, 'cmdline'), _cwd(proc, p)):
            live_folders.update(m.group(0) for m in FOLDER.finditer(s))
    page = os.sysconf('SC_PAGE_SIZE') if hasattr(os, 'sysconf') else 4096
    try:
        boot = time.time() - float((proc / 'uptime').read_text().split()[0])
    except (OSError, ValueError, IndexError):
        boot = 0.0
    hz = os.sysconf('SC_CLK_TCK') if hasattr(os, 'sysconf') else 100
    out = []
    for root in orphans:
        cmd, cwd = _read(proc, root, 'cmdline'), _cwd(proc, root)
        tree = subtree(root, kids, mine)
        folders = {m.group(0) for s in (cmd, cwd) for m in FOLDER.finditer(s)}
        kind, why = '', ''
        if folders:
            kind, why = 'folder', ', '.join(sorted(folders))
        profile = throwaway_profile(cmd, roots)
        named = set().union(*(sids(proc, p) for p in tree)) if tree else set()
        if not kind and profile:
            kind, why = 'browser', profile
        if not kind and named:
            dead = named - live
            if dead and full and not (named & live):
                kind, why = 'session', 'session ' + ', '.join(sorted(dead))
            elif dead:
                kind, why = 'session?', 'session ' + ', '.join(sorted(dead)) + ' (live sessions not read in full)'
        if not kind:
            continue
        if named & live:
            act = 'keep: its agent lives'
        elif folders & live_folders:
            continue  # part of a live gate: not waste
        else:
            g = guarded(proc, root, cmd, bool(folders))
            if g in ('the person\'s', 'a window'):
                continue  # what a person uses is not waste, and not listed
            act = f'keep: {g}' if g else ('report: in doubt' if kind == 'session?' else 'end?')
        start = mine[root]['start']
        out.append({'id': f'{root}@{start}', 'pid': root, 'start': start, 'kind': kind,
                    'what': cmd.replace('\0', ' ').strip()[:200], 'why': why,
                    'size': sum(mine[p]['rss'] for p in tree if p in mine) * page,
                    'since': round(boot + int(start) / hz) if boot else None,
                    'tree': tree, 'profile': profile, 'act': act})
    return out


def end(pids: list[int], grace: float = GRACE) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for p in pids:
            try:
                os.kill(p, sig)
            except OSError:
                pass
        if sig == signal.SIGTERM:
            deadline = time.monotonic() + grace
            while time.monotonic() < deadline and any(Path(f'/proc/{p}').exists() and _state(p) not in 'ZX' for p in pids):
                time.sleep(0.1)


def _state(pid: int) -> str:
    try:
        return Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[0]
    except (OSError, IndexError):
        return 'X'


class Watcher:
    """Home's waste watcher: `tick` every EVERY s; remembers when each finding was first seen."""

    def __init__(self, store: Path | None, proc: Path = Path('/proc'), mode_fn=mode, look_fn=None,
                 second: float = SECOND_LOOK, grace: float = GRACE):
        self.store, self.proc, self.mode_fn, self.second, self.grace = store, proc, mode_fn, second, grace
        self.look_fn = look_fn or (lambda: look(proc))
        self.seen: dict[str, float] = {}
        self.at = -1e9

    def tick(self, now: float | None = None) -> list[dict]:
        now = time.time() if now is None else now
        m = self.mode_fn()
        if m == 'off':
            return []
        self.look_stuck(now)
        self.look_disk(now, m)
        found = self.look_fn()
        self.seen = {f['id']: self.seen.get(f['id'], now) for f in found}
        ended = []
        for f in found:
            if f['act'] != 'end?':
                continue
            if now - self.seen[f['id']] < self.second or m != 'end':
                continue
            if table(self.proc).get(f['pid'], {}).get('start') != f['start']:
                continue  # gone, or its pid is another process now
            end(f['tree'], self.grace)
            if f['profile']:
                shutil.rmtree(f['profile'], ignore_errors=True)
            f['act'] = 'ended'
            ended.append(f)
            self.write(now, f)
        return ended

    def look_stuck(self, now: float) -> list[dict]:
        """F909: tell, once, of work that spins or stands still (waste_stuck). Only when watching /proc."""
        if self.proc != Path('/proc') or not sys.platform.startswith('linux'):
            return []
        from agent_runner import waste_stuck
        try:
            if getattr(self, 'stuck', None) is None:
                self.stuck = waste_stuck.Stuck()
            return waste_stuck.tell(self.stuck, now, waste_stuck.observe(self.proc))
        except Exception:  # noqa: BLE001 - the watcher goes on without it
            return []

    def look_disk(self, now: float, m: str) -> list[dict]:
        """F911: remove ended sessions' scratch folders (waste_disk), once an hour, only in "end" mode."""
        if m != 'end' or self.proc != Path('/proc') or not sys.platform.startswith('linux'):
            return []
        from agent_runner import waste_disk
        if now - getattr(self, 'disk_at', -1e9) < waste_disk.EVERY:
            return []
        self.disk_at = now
        try:
            gone = waste_disk.clean_scratch(waste_disk.temp_roots(), now)
        except Exception:  # noqa: BLE001 - the watcher goes on without it
            return []
        for g in gone:
            self.write(now, {'what': g['path'], 'kind': 'scratch', 'why': 'ended session\'s scratch folder',
                             'size': g['size']})
        try:  # F911a: gate trees unused for the gate age limit
            from agent_runner import waste_gates
            gates = waste_gates.clean_gates(waste_gates.gate_roots(), now)
        except Exception:  # noqa: BLE001 - the watcher goes on without it
            gates = []
        for g in gates:
            self.write(now, {'what': g['path'], 'kind': 'gate', 'why': f'gate tree unused for {waste_gates.AGE / 86400:g} days',
                             'size': g['size']})
        try:  # F911b: build output of idle, fully pushed repair trees
            from agent_runner import waste_repair
            builds = waste_repair.clean_repairs(waste_repair.project_homes(), now)
        except Exception:  # noqa: BLE001 - the watcher goes on without it
            builds = []
        for g in builds:
            self.write(now, {'what': g['path'], 'kind': 'build', 'why': 'idle repair tree\'s build output',
                             'size': g['size']})
        try:  # F928: ended sessions' big logs, idle temp folders, merged task worktrees (waste_logs)
            from agent_runner import waste_logs
            homes = waste_logs_homes()
            logs = waste_logs.clean(homes, waste_disk.temp_roots(), now)
            self.choices = waste_logs.choices(homes)
        except Exception:  # noqa: BLE001 - the watcher goes on without it
            logs = []
        why = {'log': 'ended session\'s big log', 'temp': 'idle temp folder', 'worktree': 'merged task worktree'}
        for g in logs:
            self.write(now, {'what': g['path'], 'kind': g['kind'], 'why': why.get(g['kind'], g['kind']),
                             'size': g['size']})
        return gone + gates + builds + logs

    def write(self, now: float, f: dict) -> None:
        if not self.store:
            return
        try:
            self.store.mkdir(parents=True, exist_ok=True)
            with (self.store / LOG).open('a', encoding='utf-8') as h:
                h.write(json.dumps({'when': round(now), 'what': f['what'], 'kind': f['kind'], 'why': f['why'],
                                    'mb': round(f['size'] / 2 ** 20)}) + '\n')
        except OSError:
            pass


def waste_logs_homes() -> list[Path]:
    """Every project's run home (where session logs and task worktrees are)."""
    from agent_runner import waste_repair
    return waste_repair.project_homes()


def clean_choices() -> list[dict]:
    """F928: big logs never removed by themselves, as Clean choices with their size."""
    try:
        from agent_runner import waste_logs
        return waste_logs.choices(waste_logs_homes())
    except Exception:  # noqa: BLE001
        return []


def endings(store: Path, since: float) -> list[dict]:
    out = []
    try:
        lines = (store / LOG).read_text(encoding='utf-8').splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get('when', 0) >= since:
            out.append(d)
    return out


def main(argv: list[str]) -> int:
    """`agent-runner waste`: the findings now and the last day's endings. Ends nothing."""
    if argv and argv[0] in ('-h', '--help'):
        print('usage: agent-runner waste\n  lists what no run or session needs any more, and what Runner Home '
              'ended in the last day; ends nothing.\n  [home] waste = "end" (default), "report" or "off" in '
              '~/.config/agent-runner/runner.toml')
        return 0
    if not sys.platform.startswith('linux'):
        print('waste: only on Linux')
        return 0
    from agent_runner.home import config_dir
    found = look()
    print(f'waste watcher: {mode()}')
    if not found:
        print('nothing found')
    for f in found:
        act = 'would end after a second look 10 min apart' if f['act'] == 'end?' else f['act']
        when = time.strftime('%Y-%m-%d %H:%M', time.localtime(f['since'])) if f['since'] else '?'
        print(f"- {f['pid']} ({f['kind']}: {f['why']}) {round(f['size'] / 2 ** 20)} MB since {when}\n"
              f"    {f['what'][:160]}\n    {act}")
    picks = clean_choices()
    print(f'Clean choices (big logs, never removed by themselves): {len(picks)}')
    for c in picks:
        print(f"- {round(c['size'] / 2 ** 20)} MB {c['path'][:120]}")
    done = endings(config_dir(), time.time() - 86400)
    print(f'ended in the last day: {len(done)}')
    for d in done:
        print(f"- {time.strftime('%Y-%m-%d %H:%M', time.localtime(d['when']))} {d['mb']} MB {d['what'][:120]}")
    return 0
