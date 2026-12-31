"""F911c: the waste watcher's disk side, logs and leftovers. Three kinds, each with two sides:

- Session logs in a run home (`<home>/<session>.log`): a log over LOG_SIZE whose session has ended (its
  `<session>.exit` is there), idle for IDLE and held open by no process, is removed by itself. A big log with
  no `.exit` (a slot's log, a session that may still run) is never removed: it is one Clean choice with its size.
- Temp folders this repo's code makes (`/tmp/<one of PREFIXES>…`, throwaway and remade on need): removed when
  idle for IDLE with no process working in them.
- Task worktrees (`<home>/worktrees/<name>`): removed (git worktree remove) when idle for MERGED_AGE, with no
  uncommitted file, HEAD on a remote branch (pushed) and on the main branch (merged), nothing working in it.
  One that is merged and clean but whose HEAD is on no remote stays and is never offered: unpushed work.

Never a project's own files: only these named places are looked at, no symlink is followed, and each path is
looked at again just before it goes."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from agent_runner import vitals, waste_disk

IDLE = 86400.0  # s untouched before an ended log or a temp folder goes
MERGED_AGE = 7 * 86400.0  # s untouched before a merged task worktree goes
LOG_SIZE = 5 * 1024 * 1024  # bytes: smaller logs are not worth a look
EVERY = waste_disk.EVERY
PREFIXES = ('agent-runner-plan-', 'ar-dev-', 'push-left-', 'need-sweep-', 'nightly-full-', 'premerge-')
SESSION_LOG = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.log')


def _mtime(p: Path) -> float:
    try:
        return p.lstat().st_mtime
    except OSError:
        return 0.0


def _size(p: Path) -> int:
    try:
        return p.lstat().st_size
    except OSError:
        return 0


def big_logs(home: Path, size: int = LOG_SIZE) -> list[Path]:
    """Every `*.log` straight in the run home over `size` bytes, no symlink."""
    try:
        logs = [p for p in Path(home).glob('*.log') if not p.is_symlink() and p.is_file()]
    except OSError:
        return []
    return sorted(p for p in logs if _size(p) > size)


def ended_log(p: Path) -> bool:
    """A session's log whose session has ended (its .exit file is beside it)."""
    return bool(SESSION_LOG.fullmatch(p.name)) and p.with_suffix('.exit').exists()


def removable_logs(home: Path, now: float, used: list[str], idle: float = IDLE) -> list[Path]:
    return [p for p in big_logs(home) if ended_log(p) and now - _mtime(p) >= idle
            and not waste_disk.in_use(p, used)]


def temp_folders(roots: list[Path]) -> list[Path]:
    """This repo's own throwaway folders straight under the temp roots, no symlink."""
    out = []
    for r in roots:
        try:
            out += [d for d in Path(r).iterdir()
                    if d.name.startswith(PREFIXES) and not d.is_symlink() and d.is_dir()]
        except OSError:
            continue
    return sorted(out)


def removable_temps(roots: list[Path], now: float, used: list[str], written=vitals.newest_write,
                    idle: float = IDLE) -> list[Path]:
    return [d for d in temp_folders(roots) if now - written(d) >= idle and not waste_disk.in_use(d, used)]


def _git(d: Path, *args: str):
    try:
        return subprocess.run(['git', '-C', str(d), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None


def worktrees(home: Path) -> list[Path]:
    w = Path(home) / 'worktrees'
    try:
        return sorted(d for d in w.iterdir() if not d.is_symlink() and (d / '.git').is_file())
    except OSError:
        return []


def worktree_keeps(d: Path, main: str = 'main') -> str:
    """Why task worktree `d` stays ('' when it may go): uncommitted, unpushed or not merged."""
    r = _git(d, 'status', '--porcelain')
    if r is None or r.returncode:
        return 'status not readable'
    if r.stdout.strip():
        return 'uncommitted files'
    r = _git(d, 'for-each-ref', '--count=1', '--contains', 'HEAD', '--format=%(refname)', 'refs/remotes')
    if r is None or r.returncode or not r.stdout.strip():
        return 'HEAD on no remote (unpushed)'
    r = _git(d, 'merge-base', '--is-ancestor', 'HEAD', main)
    if r is None or r.returncode:
        return 'not merged'
    return ''


def removable_worktrees(home: Path, now: float, used: list[str], written=vitals.newest_write,
                        kept=worktree_keeps, age: float = MERGED_AGE) -> list[Path]:
    return [d for d in worktrees(home) if now - written(d) >= age and not waste_disk.in_use(d, used)
            and not kept(d)]


def remove_worktree(d: Path) -> None:
    """git worktree remove (refuses a dirty tree itself), else nothing."""
    common = _git(d, 'rev-parse', '--git-common-dir')
    if common is None or common.returncode:
        raise OSError('not a worktree')
    main = (d / common.stdout.strip()).resolve().parent
    r = _git(main, 'worktree', 'remove', str(d))
    if r is None or r.returncode:
        raise OSError(r.stderr if r else 'git failed')


def clean(homes: list[Path], roots: list[Path], now: float, proc: Path = Path('/proc'), size=vitals.du,
          written=vitals.newest_write, kept=worktree_keeps, rm=shutil.rmtree, rm_tree=remove_worktree) -> list[dict]:
    """Remove what may go by itself. [{'path', 'size', 'kind'}] removed."""
    out = []

    def gone(p: Path, kind: str, n: int, fn) -> None:
        try:
            fn(p)
        except OSError:
            return
        if not p.exists():
            out.append({'path': str(p), 'size': n, 'kind': kind})

    for h in homes:
        for p in removable_logs(h, now, waste_disk.used_paths(proc)):
            if ended_log(p) and not waste_disk.in_use(p, waste_disk.used_paths(proc)) and now - _mtime(p) >= IDLE:
                gone(p, 'log', _size(p), Path.unlink)
        for d in removable_worktrees(h, now, waste_disk.used_paths(proc), written, kept):
            if not waste_disk.in_use(d, waste_disk.used_paths(proc)) and now - written(d) >= MERGED_AGE and not kept(d):
                gone(d, 'worktree', size(d), rm_tree)
    for d in removable_temps(roots, now, waste_disk.used_paths(proc), written):
        if not waste_disk.in_use(d, waste_disk.used_paths(proc)) and now - written(d) >= IDLE:
            gone(d, 'temp', size(d), rm)
    return out


def choices(homes: list[Path]) -> list[dict]:
    """Big logs that are not removed by themselves (no ended session): one Clean choice each, with its size."""
    return [{'path': str(p), 'size': _size(p), 'kind': 'log', 'why': 'big log of a slot or a session that may still run'}
            for h in homes for p in big_logs(h) if not ended_log(p)]
