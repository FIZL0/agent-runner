"""F859: one build budget for the whole machine, across every run on it.

Each run notes in a shared folder how many slots and gates it has live (`note`); `hold` keeps a run from starting a
task or a merge gate while the kernel's io or memory pressure (some avg60, /proc/pressure) is past `[run]
pressure_limit` and other work is live on the machine (a lone run still starts one, so nothing waits for ever);
`jobs_env` gives sessions and gates CARGO_BUILD_JOBS and MAKEFLAGS -j from the cores over the live slots and gates of
all runs, unless the environment or a cargo config sets jobs already. Off Linux, or with no pressure files: as before.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

PRESSURE = Path('/proc/pressure')
DEFAULT_LIMIT = 40.0  # percent of the last minute some task stalled; a healthy busy machine stays under it
STALE = 600  # s: a note older than this, or whose run is gone, counts for nothing
SAID: list[str] = ['']
SINCE: list[float] = [0.0]  # F871a: when the current hold began


def budget_dir() -> Path:
    base = os.environ.get('XDG_CACHE_HOME') or str(Path.home() / '.cache')
    return Path(base) / 'agent-runner' / 'machine-budget'


def avg60(f: Path) -> float | None:
    """The `some avg60` of a pressure file, None when it is not there or unreadable."""
    try:
        for line in f.read_text().splitlines():
            if line.startswith('some'):
                return float(dict(p.split('=', 1) for p in line.split()[1:])['avg60'])
    except (OSError, ValueError, KeyError):
        return None
    return None


def pressed(limit: float, root: Path | None = None) -> str:
    """'io pressure 85% (over 40%)' when io or memory pressure is past `limit`, else ''."""
    root = root or PRESSURE
    for kind in ('io', 'memory'):
        v = avg60(root / kind)
        if v is not None and limit and v > limit:
            return f'{kind} pressure {v:.0f}% over the last minute (limit {limit:g}%)'
    return ''


def _key(project: str) -> str:
    return hashlib.sha1(project.encode()).hexdigest()[:16]


def note(project: str, live: int, d: Path | None = None) -> None:
    """Record that the run of `project` (this process) has `live` slots and gates going."""
    d = d or budget_dir()
    try:
        d.mkdir(parents=True, exist_ok=True)
        f = d / f'{_key(project)}.json'
        tmp = f.with_suffix('.tmp')
        tmp.write_text(json.dumps({'pid': os.getpid(), 'live': int(live), 'at': time.time(), 'project': project}))
        tmp.replace(f)
    except OSError:
        pass


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def live_counts(d: Path | None = None, now: float | None = None) -> dict[str, int]:
    """{project: live slots and gates} of every run on the machine whose note is fresh and whose process lives."""
    d, now, out = d or budget_dir(), now or time.time(), {}
    try:
        files = list(d.glob('*.json'))
    except OSError:
        return out
    for f in files:
        try:
            n = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if now - n.get('at', 0) < STALE and _alive(int(n.get('pid', 0))):
            out[n.get('project', f.stem)] = int(n.get('live', 0))
        elif now - n.get('at', 0) >= STALE or not _alive(int(n.get('pid', 0))):
            try:  # T228: a gone run's note is removed, so the folder does not grow with every run ever started
                f.unlink()
            except OSError:
                pass
    return out


def others_live(project: str, d: Path | None = None) -> int:
    return sum(v for k, v in live_counts(d).items() if k != project)


def hold(project: str, own_live: int, limit: float = DEFAULT_LIMIT, root: Path | None = None,
         d: Path | None = None, say=None) -> str:
    """Why a new task or gate must wait now, else ''. Nothing live anywhere on the machine: never held. Said once per
    spell through `say`. Running work is never stopped for this."""
    why = pressed(limit, root)
    if why and own_live + others_live(project, d) <= 0:
        why = ''  # the lone-run case: something must run, or it waits for ever
    if why and why.split(' ', 1)[0] != SAID[0].split(' ', 1)[0] and say:
        say(f'machine busy: {why}: no new task or gate starts until it eases')
    if why and not SAID[0]:
        SINCE[0] = time.time()
    elif SAID[0] and not why and SINCE[0]:
        kind = 'memory' if SAID[0].startswith('memory') else 'pressure'
        record(kind, project, time.time() - SINCE[0], d)
        SINCE[0] = 0.0
    SAID[0] = why
    return why


def cargo_sets_jobs(cwd: Path | None, home: Path | None = None) -> bool:
    """A cargo config (in `cwd` or a folder above it, or the person's own) sets `jobs`."""
    places = []
    if cwd:
        places += [p / '.cargo' for p in (Path(cwd), *Path(cwd).parents)]
    places.append(Path(os.environ.get('CARGO_HOME') or (home or Path.home()) / '.cargo'))
    for p in places:
        for name in ('config.toml', 'config'):
            try:
                if any(line.split('=', 1)[0].strip() == 'jobs' for line in (p / name).read_text().splitlines()):
                    return True
            except OSError:
                continue
    return False


def jobs(project: str, own_live: int, d: Path | None = None, cores: int | None = None) -> int:
    """The cores over the live slots and gates of every run on the machine, at least 1."""
    cores = cores or os.cpu_count() or 1
    return max(1, cores // max(1, own_live + others_live(project, d)))


def jobs_env(project: str, own_live: int, env: dict | None = None, cwd: Path | None = None,
             d: Path | None = None, cores: int | None = None, home: Path | None = None) -> dict[str, str]:
    """CARGO_BUILD_JOBS and MAKEFLAGS for a session or gate, leaving out what `env` or a cargo config sets."""
    env = os.environ if env is None else env
    j, out = jobs(project, own_live, d, cores), {}
    if 'CARGO_BUILD_JOBS' not in env and not cargo_sets_jobs(cwd, home):
        out['CARGO_BUILD_JOBS'] = str(j)
    mf = env.get('MAKEFLAGS', '')
    if '-j' not in mf and '--jobs' not in mf:
        out['MAKEFLAGS'] = f'{mf} -j{j}'.strip()
    return out


# --- F871a: a log of what held work on this machine, for vitals' slot advice
HELD_LOG = 'held.jsonl'
HELD_KEEP = 24 * 3600  # s: older lines are dropped when the log is written


def record(kind: str, project: str = '', secs: float = 0, d: Path | None = None, now: float | None = None) -> None:
    """Note one thing that held work: kind 'memory' | 'pressure' | 'guard_kill' | 'swap' | 'waited' (ready tasks
    waited for a free slot) | 'idle' (a project ran nothing), with how many seconds it lasted."""
    d = d or budget_dir()
    now = time.time() if now is None else now
    try:
        d.mkdir(parents=True, exist_ok=True)
        with (d / HELD_LOG).open('a') as f:
            f.write(json.dumps({'t': now, 'kind': kind, 'project': project, 'secs': secs}) + '\n')
    except OSError:
        pass


def held(window: float = 6 * 3600, d: Path | None = None, now: float | None = None) -> list[dict]:
    """The records of the last `window` seconds, oldest first."""
    now = time.time() if now is None else now
    out = []
    try:
        lines = ((d or budget_dir()) / HELD_LOG).read_text().splitlines()
    except OSError:
        return []
    for ln in lines:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict) and now - r.get('t', 0) <= window:
            out.append(r)
    return out
