"""F911: the waste watcher's disk side, part 1. Claude Code keeps a session's scratch space in
`<temp>/claude-<uid>/s/<12 digits>/` (scratchpad/). vitals.session_folders only walks
`claude-<uid>/<project slug>/<session UUID>/`, so these are never seen, never ended, and pile up.

The 12-digit name names no session, so "ended" here is: nothing written under it for IDLE, and no process
has its working folder or an open file in it. Then Home's waste watcher removes it (it is a session's own
scratch, made again by a session that needs it)."""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from agent_runner import vitals

IDLE = vitals.MAIN_ENDED_AFTER  # a day: no session id to ask about, so the longer of the ended-session limits
SCRATCH = re.compile(r'\d{12}')
EVERY = 3600.0  # s between disk looks


def scratch_folders(roots: list[Path]) -> list[Path]:
    """Every `claude-<uid>/s/<12 digits>` folder under these temp roots, no symlink on the way."""
    out = []
    for root in roots:
        for s in root.glob('claude-*/s'):
            if not re.fullmatch(r'claude-\d+', s.parent.name):
                continue
            out += [d for d in vitals._dirs(s) if SCRATCH.fullmatch(d.name) and vitals.inside(root, d)]
    return out


def used_paths(proc: Path = Path('/proc')) -> list[str]:
    """Every process's working folder and open files."""
    out = []
    try:
        pids = [d for d in proc.iterdir() if d.name.isdigit()]
    except OSError:
        return out
    for d in pids:
        try:
            out.append(os.readlink(d / 'cwd'))
        except OSError:
            pass
        try:
            fds = list((d / 'fd').iterdir())
        except OSError:
            continue
        for f in fds:
            try:
                out.append(os.readlink(f))
            except OSError:
                pass
    return out


def in_use(d: Path, used: list[str]) -> bool:
    here = str(d.resolve())
    return any(u == here or u.startswith(here + os.sep) for u in used)


def ended_scratch(roots: list[Path], now: float, used: list[str], written=vitals.newest_write) -> list[Path]:
    """The scratch folders idle for IDLE with nothing working in them."""
    return [d for d in scratch_folders(roots) if now - written(d) >= IDLE and not in_use(d, used)]


def clean_scratch(roots: list[Path], now: float, proc: Path = Path('/proc'), size=vitals.du,
                  rm=shutil.rmtree) -> list[dict]:
    """Remove the ended scratch folders, each looked at again just before. [{'path', 'size'}] removed."""
    out = []
    for d in ended_scratch(roots, now, used_paths(proc)):
        if in_use(d, used_paths(proc)) or now - vitals.newest_write(d) < IDLE:
            continue
        n = size(d)
        try:
            rm(d)
        except OSError:
            continue
        if not d.exists():
            out.append({'path': str(d), 'size': n})
    return out


def temp_roots() -> list[Path]:
    import tempfile
    seen, out = set(), []
    for r in (os.environ.get('CLAUDE_CODE_TMPDIR'), tempfile.gettempdir(), None if os.name == 'nt' else '/tmp'):
        if r and Path(r).is_dir() and (k := str(Path(r).resolve())) not in seen:
            seen.add(k)
            out.append(Path(r))
    return out
