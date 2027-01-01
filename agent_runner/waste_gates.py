"""F911a: the waste watcher's disk side, gates. A gate tree (`<run home>/gates/gate<n>`, gate_pool) is kept warm
for the next gate and only trimmed just before a gate starts in it; a gate tree no gate has used for AGE (the
gate age limit) is removed whole, and the pool makes it again (`gate_pool.ensure_worktree`) when a gate needs it.

Only an idle gate tree goes: nothing written in it for AGE, no process working or holding a file in it, no
uncommitted change, and its HEAD commit on some branch or remote (never unpushed work). Each tree is looked at
again just before it goes."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from agent_runner import vitals, waste_disk

AGE = 7 * 86400.0  # the gate age limit: a gate tree unused this long is removed
EVERY = waste_disk.EVERY


def gate_roots() -> list[Path]:
    """The `gates/` folder of every project Home lists."""
    from agent_runner import home
    out = []
    for r in home.projects():
        try:
            p = vitals.Project.of(r)
        except Exception:  # noqa: BLE001 - a project that cannot be read is skipped
            p = None
        if p and (p.home / 'gates').is_dir():
            out.append(p.home / 'gates')
    return out


def gate_trees(roots: list[Path]) -> list[Path]:
    out = []
    for root in roots:
        try:
            out += [d for d in Path(root).iterdir() if re.fullmatch(r'gate\d+', d.name) and not d.is_symlink()
                    and (d / '.git').is_file()]
        except OSError:
            pass
    return sorted(out)


def _git(d: Path, *args: str) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(['git', *args], cwd=str(d), capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None


def last_used(d: Path) -> float:
    """When a gate last worked in tree `d`: the newest of its git record (HEAD, index, logs/HEAD: every gate
    checks its merge out there) and the tree's top folder. Cheap: no walk of the build output."""
    times = []
    for p in [d, d / '.git']:
        try:
            times.append(p.stat().st_mtime)
        except OSError:
            pass
    try:
        line = (d / '.git').read_text().strip()
        git = Path(line.split('gitdir:', 1)[1].strip()) if line.startswith('gitdir:') else None
    except OSError:
        git = None
    if git is not None:
        for name in ('HEAD', 'index', 'ORIG_HEAD', 'logs/HEAD'):
            try:
                times.append((git / name).stat().st_mtime)
            except OSError:
                pass
    return max(times) if times else float('inf')


def kept_work(d: Path) -> str:
    """Why gate tree `d` holds work that must stay ('' when none): uncommitted changes, or a HEAD on no ref."""
    r = _git(d, '--no-optional-locks', 'status', '--porcelain')  # no index refresh: that would make it look used
    if r is None or r.returncode:
        return 'git status failed'
    if r.stdout.strip():
        return 'uncommitted changes'
    r = _git(d, 'for-each-ref', '--count=1', '--contains', 'HEAD', '--format=%(refname)', 'refs/heads', 'refs/remotes')
    if r is None or r.returncode:
        return 'refs not readable'
    if not r.stdout.strip() and not _remakeable_merge(d):
        return 'HEAD on no branch or remote (unpushed)'
    return ''


def _on_ref(d: Path, rev: str) -> bool:
    r = _git(d, 'for-each-ref', '--count=1', '--contains', rev, '--format=%(refname)', 'refs/heads', 'refs/remotes')
    return bool(r and not r.returncode and r.stdout.strip())


def _remakeable_merge(d: Path, rev: str = 'HEAD', depth: int = 20) -> bool:
    """F929: `rev` is a gate's test-merge (a merge commit) whose every parent is on a branch or remote, or is
    itself such a merge (queued merges stack): the merge can be made again, so dropping it loses no work."""
    if depth <= 0:
        return False
    r = _git(d, 'rev-list', '--parents', '-n', '1', rev)
    if r is None or r.returncode:
        return False
    parents = r.stdout.split()[1:]
    return len(parents) >= 2 and all(_on_ref(d, p) or _remakeable_merge(d, p, depth - 1) for p in parents)


def old_gates(roots: list[Path], now: float, used: list[str], written=None,
              kept=kept_work, age: float = AGE) -> list[Path]:
    """The gate trees unused for `age`, with no process in them and no work to keep."""
    written = written or last_used
    return [d for d in gate_trees(roots)
            if now - written(d) >= age and not waste_disk.in_use(d, used) and not kept(d)]


def remove_tree(d: Path) -> None:
    """Remove gate tree `d` and its git worktree record."""
    common = _git(d, 'rev-parse', '--path-format=absolute', '--git-common-dir')
    repo = Path(common.stdout.strip()).parent if common and not common.returncode and common.stdout.strip() else None
    gone = d.with_name(f'.gone-{d.name}')  # renamed first: a removal cut short never leaves a half gate tree
    if gone.exists():
        shutil.rmtree(gone, ignore_errors=True)
    d.rename(gone)
    shutil.rmtree(gone, ignore_errors=True)
    if repo and repo.is_dir():
        _git(repo, 'worktree', 'prune')


def clean_gates(roots: list[Path], now: float, proc: Path = Path('/proc'), size=vitals.du,
                rm=remove_tree, written=None, kept=kept_work, age: float = AGE) -> list[dict]:
    """Remove the old idle gate trees, each looked at again just before. [{'path', 'size'}] removed."""
    out, written = [], written or last_used
    for d in old_gates(roots, now, waste_disk.used_paths(proc), written, kept, age):
        if waste_disk.in_use(d, waste_disk.used_paths(proc)) or now - written(d) < age or kept(d):
            continue
        n = size(d)
        try:
            rm(d)
        except OSError:
            continue
        if not d.exists():
            out.append({'path': str(d), 'size': n})
    return out
