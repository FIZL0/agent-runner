"""F911b: the waste watcher's disk side, repair trees. A project's repair tree (`<run home>/repair`, made by
merge_run for repair sessions) keeps its build output (target/ and the like) between repairs, often many GB;
only the person's Trim builds button visited it before.

Its build output goes (build_clean.trim_folders: marked build folders git lets go, nothing a person's) when the
tree is idle and fully pushed: nothing done in it for IDLE, no process working or holding a file in it,
and its HEAD on some branch or remote (uncommitted files are never touched). The tree itself stays (the next
repair reuses it).
Each tree is looked at again just before its build output goes."""
from __future__ import annotations

import shutil
from pathlib import Path

from agent_runner import build_clean, vitals, waste_disk, waste_gates

IDLE = 86400.0  # s with no repair in the tree before its build output goes
EVERY = waste_disk.EVERY


def repair_trees(homes: list[Path]) -> list[Path]:
    """The `repair` worktree of each run home, no symlink."""
    out = []
    for h in homes:
        d = Path(h) / 'repair'
        if not d.is_symlink() and (d / '.git').is_file():
            out.append(d)
    return sorted(out)


def project_homes() -> list[Path]:
    from agent_runner import home
    out = []
    for r in home.projects():
        try:
            p = vitals.Project.of(r)
        except Exception:  # noqa: BLE001 - a project that cannot be read is skipped
            p = None
        if p and p.home.is_dir():
            out.append(p.home)
    return out


def unpushed(d: Path) -> str:
    """Why repair tree `d` keeps its build output ('' when none): its HEAD on no branch or remote. Uncommitted
    changes do not keep it: only build folders git ignores and lets go are removed, so they are never touched
    (a repair session often leaves an untracked plan/LESSONS.md behind)."""
    r = waste_gates._git(d, 'for-each-ref', '--count=1', '--contains', 'HEAD', '--format=%(refname)',
                         'refs/heads', 'refs/remotes')
    if r is None or r.returncode:
        return 'refs not readable'
    return '' if r.stdout.strip() else 'HEAD on no branch or remote (unpushed)'


def idle_trees(homes: list[Path], now: float, used: list[str], written=waste_gates.last_used,
               kept=unpushed, idle: float = IDLE) -> list[Path]:
    return [d for d in repair_trees(homes)
            if now - written(d) >= idle and not waste_disk.in_use(d, used) and not kept(d)]


def clean_repairs(homes: list[Path], now: float, proc: Path = Path('/proc'), size=vitals.du, rm=shutil.rmtree,
                  written=waste_gates.last_used, kept=unpushed, folders=build_clean.trim_folders,
                  idle: float = IDLE) -> list[dict]:
    """Remove the build output of idle, fully pushed repair trees. [{'path', 'size'}] per folder removed."""
    out = []
    for d in idle_trees(homes, now, waste_disk.used_paths(proc), written, kept, idle):
        for f in folders(d):
            if waste_disk.in_use(d, waste_disk.used_paths(proc)) or now - written(d) < idle or kept(d):
                break
            n = size(f)
            try:
                rm(f)
            except OSError:
                continue
            if not f.exists():
                out.append({'path': str(f), 'size': n})
    return out
