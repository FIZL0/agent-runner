"""F909: the waste watcher, part 2: work that spins or stands still. Runner Home looks for it with the waste
watcher (`waste.Watcher.tick`) and tells each finding once under Needs you (a device alert, as vitals does), with
what is wrong and the one action that helps; a finding that clears is dropped, and told again if it comes back.

Findings ({id, kind, root, what}):
  spin   a run's process used over SPIN_SHARE of a core for SPIN_FOR s with no new run.log line; its threads'
         stack is saved to its notes (STACKS): the run arms faulthandler on SIGUSR1 at its start (`arm`), and the
         watcher sends that signal, as ptrace is not allowed here
  queue  a merge queue with entries, no gate or repair running and nothing landed for QUEUE_FOR s, while no
         pause, usage limit or wait holds it
  idle   a session of a run made no turn (its transcript did not change) and used no CPU for [run] idle_timeout
  hog    a process under a run (a gate, a session, their tools) used over SPIN_SHARE of a core for HOG_FOR s
         and wrote nothing to its output file

`Stuck.tick` is pure over `observe`'s readings, so tests feed it fixtures.
"""
from __future__ import annotations

import faulthandler
import json
import os
import re
import signal
import time
from pathlib import Path

SPIN_SHARE = 0.8
SPIN_FOR = 600.0
QUEUE_FOR = 1800.0
HOG_FOR = 3600.0
IDLE_FOR = 900.0      # [run] idle_timeout's default
STACKS = 'stacks.txt'

_armed = None  # the open file faulthandler writes to; kept for the process's life


def arm(path: Path) -> bool:
    """At a run's start: on SIGUSR1, write every thread's stack to `path` (appended). False where it cannot."""
    global _armed
    if not hasattr(signal, 'SIGUSR1'):
        return False
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        f = open(path, 'a', encoding='utf-8')  # noqa: SIM115 - open for the process's life
        faulthandler.register(signal.SIGUSR1, file=f, all_threads=True, chain=False)
    except (OSError, ValueError, RuntimeError, AttributeError):
        return False
    if _armed:
        try:
            _armed.close()
        except OSError:
            pass
    _armed = f
    return True


def dump(pid: int, path: Path, wait: float = 3.0) -> str:
    """Ask the run `pid` for its threads' stack (SIGUSR1) and return what it wrote to `path`, or ''."""
    path = Path(path)
    try:
        before = path.stat().st_size
    except OSError:
        before = 0
    try:
        os.kill(pid, signal.SIGUSR1)
    except (OSError, AttributeError):
        return ''
    deadline, size = time.monotonic() + wait, before
    while time.monotonic() < deadline:
        time.sleep(0.1)
        try:
            now = path.stat().st_size
        except OSError:
            continue
        if now > before and now == size:  # grown, and done growing
            break
        size = now
    try:
        with path.open('rb') as f:
            f.seek(before)
            return f.read().decode(errors='replace')
    except OSError:
        return ''


# --- readings --------------------------------------------------------------------------------------------------

def _read(proc: Path, pid: int, name: str) -> str:
    try:
        return (proc / str(pid) / name).read_bytes().decode(errors='replace')
    except OSError:
        return ''


def _mtime(p) -> float | None:
    try:
        return Path(p).stat().st_mtime
    except (OSError, TypeError):
        return None


def ticks(proc: Path, pid: int) -> tuple[str, int] | None:
    """(start, utime + stime) of `pid`, or None."""
    try:
        v = (proc / str(pid) / 'stat').read_text(errors='replace').rsplit(')', 1)[1].split()
        return v[19], int(v[11]) + int(v[12])
    except (OSError, IndexError, ValueError):
        return None


def out_mtime(proc: Path, pid: int) -> float | None:
    """When `pid`'s output file (fd 1) last changed; None when it is not a file (a pipe, a terminal)."""
    try:
        t = os.readlink(proc / str(pid) / 'fd' / '1')
    except OSError:
        return None
    return _mtime(t) if t.startswith('/') and Path(t).is_file() else None


def transcript_mtime(sid: str, home: Path | None = None) -> float | None:
    """When the session `sid`'s transcript last changed: a turn writes to it."""
    base = (home or Path.home()) / '.claude' / 'projects'
    try:
        found = [_mtime(p) for p in base.glob(f'*/{sid}.jsonl')]
    except OSError:
        return None
    found = [m for m in found if m]
    return max(found) if found else None


def session_id(proc: Path, pid: int) -> str:
    """The session id of an agent process (its --session-id or --resume argument, or a claude with the
    session's id in its environment), or ''."""
    from agent_runner import waste
    argv = _read(proc, pid, 'cmdline').split('\0')
    for flag in ('--session-id', '--resume'):
        if flag in argv[:-1]:
            return argv[argv.index(flag) + 1]
    if _read(proc, pid, 'comm').strip().startswith('claude') and (ids := waste.sids(proc, pid)):
        return sorted(ids)[0]
    return ''


def observe(proc: Path = Path('/proc'), uid: int | None = None) -> dict:
    """What `Stuck.tick` reads: {'runs', 'queues', 'sessions', 'procs', 'hz'} of this user's runs."""
    from agent_runner import reaper, waste
    from agent_runner.config import Config, main_checkout
    if uid is None and os.name != 'nt':  # B1365: no uids on Windows
        uid = os.getuid()
    procs = {p: v for p, v in waste.table(proc).items() if uid is None or v['uid'] == uid}
    kids = waste.kids_of(procs)
    out: dict = {'runs': [], 'queues': [], 'sessions': [], 'procs': [],
                 'hz': os.sysconf('SC_CLK_TCK') if hasattr(os, 'sysconf') else 100}
    seen_pids: set[int] = set()
    for pid in procs:
        cmd = _read(proc, pid, 'cmdline')
        m = reaper.RUNNER.search(cmd)
        if not m or m.group(0).rstrip('\0').endswith(('\0home', '\0page-only')):
            continue  # Home and page-only hold no run
        shim = '\0--slot-shim\0' in cmd  # a slot's or control session's host: its work, not a run
        control = shim and re.search(r'/control\d+\.job', cmd) is not None  # a control session waits for the person
        try:
            c = Config(Path(os.readlink(proc / str(pid) / 'cwd')))
            root = main_checkout(c.root)
            notes = c.notes()
            idle = float(c.run.get('idle_timeout') or IDLE_FOR)
        except (OSError, SystemExit, ValueError, KeyError, TypeError, AttributeError):
            continue
        t = ticks(proc, pid)
        if not t:
            continue
        if not shim:
            out['runs'].append({'root': str(root), 'pid': pid, 'start': t[0], 'ticks': t[1],
                                'log': _mtime(notes / 'run.log'), 'notes': str(notes)})
            try:
                st = json.loads((notes / 'STATE').read_text(encoding='utf-8'))
            except (OSError, ValueError):
                st = {}
            out['queues'].append({'root': str(root), 'st': st if isinstance(st, dict) else {}})
        for k in waste.subtree(pid, kids, procs):
            if k == pid or k in seen_pids or not (t := ticks(proc, k)):
                continue
            seen_pids.add(k)
            what = _read(proc, k, 'cmdline').replace('\0', ' ').strip()[:160]
            if not control and (sid := session_id(proc, k)):
                turns = [m for m in [transcript_mtime(sid)] + [_mtime(f) for f in notes.glob(f'{sid}.*')] if m]
                out['sessions'].append({'root': str(root), 'pid': k, 'start': t[0], 'ticks': t[1], 'sid': sid,
                                        'turn': max(turns) if turns else None, 'idle': idle, 'what': what})
            out['procs'].append({'root': str(root), 'pid': k, 'start': t[0], 'ticks': t[1],
                                 'out': out_mtime(proc, k), 'what': what})
    return out


# --- the findings ----------------------------------------------------------------------------------------------

def held(st: dict) -> bool:
    """Is the merge queue held on purpose: a pause, a stop, a usage limit, or an entry that waits?"""
    if st.get('paused') or st.get('stopping') or st.get('resets') or st.get('suspend_failed'):
        return True
    if any(w in str(st.get('state') or '').lower() for w in ('memory', 'disk', 'limit', 'waits')):
        return True  # a shortage or a limit the run says it waits on
    for e in (st.get('merge_queue') or {}).get('entries') or []:
        if e.get('paused') or e.get('wait') or e.get('waits') or e.get('state') in ('repair', 'passed'):
            return True
    return False


def _name(root: str) -> str:
    return Path(root).name or root


class Stuck:
    """Keeps each process's CPU streak and each queue's stillness between looks; `tick` gives the findings now."""

    def __init__(self, dump_fn=dump):
        self.cpu: dict[str, dict] = {}    # key -> {'ticks', 'at', 'busy', 'still'} (streak starts)
        self.queues: dict[str, dict] = {}  # root -> {'sig', 'since'}
        self.said: set[str] = set()
        self.stacks: dict[str, str] = {}  # finding id -> where its stack was saved
        self.dump_fn = dump_fn

    def _streak(self, key: str, t: int, now: float, hz: float) -> dict:
        s = self.cpu.get(key)
        if s is None:
            s = self.cpu[key] = {'ticks': t, 'at': now, 'busy': None, 'still': None, 'share': 0.0}
            return s
        dt = now - s['at']
        share = (t - s['ticks']) / hz / dt if dt > 0 else 0.0
        if share >= SPIN_SHARE:
            s['busy'] = s['busy'] if s['busy'] is not None else s['at']
        else:
            s['busy'] = None
        if t == s['ticks']:
            s['still'] = s['still'] if s['still'] is not None else s['at']
        else:
            s['still'] = None
        s['ticks'], s['at'], s['share'] = t, now, share
        return s

    def tick(self, now: float, seen: dict) -> list[dict]:
        hz, out, keys = float(seen.get('hz') or 100), [], set()
        for r in seen.get('runs') or []:
            key = f"run:{r['pid']}@{r['start']}"
            keys.add(key)
            s = self._streak(key, r['ticks'], now, hz)
            quiet = now - (r.get('log') or 0)
            if s['busy'] is not None and now - s['busy'] >= SPIN_FOR and quiet >= SPIN_FOR:
                fid = f"{key}:spin"
                if fid not in self.said and fid not in self.stacks and r.get('notes'):
                    p = Path(r['notes']) / STACKS
                    self.stacks[fid] = str(p) if self.dump_fn(r['pid'], p) else ''
                where = self.stacks.get(fid)
                out.append({'id': fid, 'kind': 'spin', 'root': r['root'], 'pid': r['pid'], 'stack': where or '',
                            'what': f"{_name(r['root'])}: the run has used {round(s['share'] * 100)}% of a core for "
                                    f"{int((now - s['busy']) // 60)} min with no new line in its run log"
                                    + (f"; its threads' stack is in {where}" if where else '')
                                    + ': restart the run (`agent-runner stop`, then `agent-runner run`)'})
        for q in seen.get('queues') or []:
            st, root = q.get('st') or {}, q['root']
            entries = (st.get('merge_queue') or {}).get('entries') or []
            busy = any(e.get('state') == 'testing' or e.get('repairing') for e in entries)
            if not entries or busy or held(st):
                self.queues.pop(root, None)
                continue
            sig = tuple(str(e.get('id')) for e in entries)
            w = self.queues.get(root)
            if not w or not set(w['ids']) <= set(sig):  # one left the queue (landed or out): the clock restarts
                w = self.queues[root] = {'ids': sig, 'since': now}
            w['ids'] = sig  # one added at the back does not restart it
            if now - w['since'] >= QUEUE_FOR:
                out.append({'id': f'queue:{root}:{sig[0]}', 'kind': 'queue', 'root': root,
                            'what': f'{_name(root)}: the merge queue holds {len(sig)} but no gate has run and nothing '
                                    f'landed for {int((now - w["since"]) // 60)} min: restart the run '
                                    f'(`agent-runner stop`, then `agent-runner run`)'})
        for x in seen.get('sessions') or []:
            key = f"ses:{x['pid']}@{x['start']}"
            keys.add(key)
            s = self._streak(key, x['ticks'], now, hz)
            idle = float(x.get('idle') or IDLE_FOR)
            if x.get('turn') is None:
                continue  # no record of its turns: no telling whether it works
            if s['still'] is not None and now - s['still'] >= idle and now - (x.get('turn') or 0) >= idle:
                out.append({'id': f'{key}:idle', 'kind': 'idle', 'root': x['root'], 'pid': x['pid'],
                            'what': f"{_name(x['root'])}: a session (pid {x['pid']}) made no turn and used no CPU for "
                                    f"{int((now - s['still']) // 60)} min: stop its task on the run page so its slot "
                                    f"starts again"})
        for x in seen.get('procs') or []:
            key = f"proc:{x['pid']}@{x['start']}"
            keys.add(key)
            s = self._streak(key, x['ticks'], now, hz)
            if x.get('out') is None:
                continue  # its output is not a file: no telling whether it writes
            if s['busy'] is not None and now - s['busy'] >= HOG_FOR and now - x['out'] >= HOG_FOR:
                out.append({'id': f'{key}:hog', 'kind': 'hog', 'root': x['root'], 'pid': x['pid'],
                            'what': f"{_name(x['root'])}: process {x['pid']} ({x.get('what', '')[:80]}) has used "
                                    f"{round(s['share'] * 100)}% of a core for {int((now - s['busy']) // 60)} min "
                                    f"with no output: end it (`kill {x['pid']}`) if no task needs it"})
        self.cpu = {k: v for k, v in self.cpu.items() if k in keys}
        ids = {f['id'] for f in out}
        self.stacks = {k: v for k, v in self.stacks.items() if k in ids}
        return out

    def fresh(self, found: list[dict]) -> list[dict]:
        """The findings not told yet; one that cleared is dropped, so it is told again if it comes back."""
        new = [f for f in found if f['id'] not in self.said]
        self.said = {f['id'] for f in found}
        return new


def tell(stuck: Stuck, now: float, seen: dict, push=None) -> list[dict]:
    """One look: the new findings, each pushed once to its project's Needs you. A push that reaches no run is
    tried again on the next look."""
    if push is None:
        from agent_runner.vitals import push_alert as push
    import socket
    new = stuck.fresh(stuck.tick(now, seen))
    for f in new:
        try:
            got = push([Path(f['root'])], f['what'], socket.gethostname())
        except Exception:  # noqa: BLE001 - a failed push must not stop the watcher
            got = 0
        if not got:
            stuck.said.discard(f['id'])
    return new
