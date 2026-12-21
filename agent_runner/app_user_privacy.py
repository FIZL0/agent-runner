"""App user privacy (F824d): the screenshots of an app-use pass live in a git-ignored folder of the worktree, are
deleted once the pass ends, and `done` refuses a commit that holds any of them; the pass's report never quotes
account content (text the pass saw on screen, like mail subjects or names)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

SHOTS = '.runner/app-use-shots'   # under .runner/, which every project's .gitignore keeps out of git
PICTURE = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.mp4', '.webm')
SHORTEST = 4                      # account text shorter than this is too common to flag (e.g. "OK")


def shots_dir(worktree: Path) -> Path:
    """The folder a pass in `worktree` writes its screenshots to, made if missing."""
    d = Path(worktree) / SHOTS
    d.mkdir(parents=True, exist_ok=True)
    return d


def ignored(worktree: Path) -> bool:
    """Does git ignore the screenshot folder of `worktree` (False when it would be committed or git fails)."""
    try:
        r = subprocess.run(['git', 'check-ignore', '-q', SHOTS + '/x.png'], cwd=worktree,
                           capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


def clear(worktree: Path) -> int:
    """Delete the pass's screenshots of `worktree` once it ends; the number of files deleted."""
    d = Path(worktree) / SHOTS
    if not d.is_dir():
        return 0
    n = sum(1 for p in d.rglob('*') if p.is_file())
    shutil.rmtree(d)
    return n


def refused(paths: list[str]) -> list[str]:
    """The paths of a commit `done` must refuse: anything in the screenshot folder, or a picture named as a shot."""
    out = []
    for p in paths:
        q = p.replace('\\', '/')
        q = q[2:] if q.startswith('./') else q
        if q.startswith(SHOTS + '/') or '/app-use-shots/' in '/' + q or (
                q.lower().endswith(PICTURE) and 'app-use' in q.lower()):
            out.append(p)
    return out


def staged(worktree: Path) -> list[str]:
    """The paths staged for commit in `worktree`."""
    try:
        r = subprocess.run(['git', 'diff', '--cached', '--name-only'], cwd=worktree,
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return []
    return [x for x in r.stdout.splitlines() if x.strip()]


def check_commit(worktree: Path) -> str | None:
    """Why `done` must refuse the commit in `worktree`, or None when it holds no screenshot of a pass."""
    bad = refused(staged(worktree))
    if bad:
        return 'refused: app-use screenshots must not be committed: ' + ', '.join(bad)
    return None


def quotes(report: str, seen: list[str]) -> list[str]:
    """The account content of `seen` (texts the pass read on screen) that the report `report` quotes."""
    low = (report or '').lower()
    return [s for s in seen if len(s.strip()) >= SHORTEST and s.strip().lower() in low]


def scrub(report: str, seen: list[str]) -> str:
    """`report` with every quote of account content in `seen` replaced by `[account content]`."""
    out = report or ''
    for s in sorted({x.strip() for x in seen if len(x.strip()) >= SHORTEST}, key=len, reverse=True):
        i = out.lower().find(s.lower())
        while i >= 0:
            out = out[:i] + '[account content]' + out[i + len(s):]
            i = out.lower().find(s.lower(), i + 17)
    return out
