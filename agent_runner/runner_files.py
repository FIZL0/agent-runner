"""B1007: the runner's own files under [run] notes (`.runner/` by default) never count as a person's edits.

A project with no `.runner/` line in .gitignore let slots commit notes files (e.g. `.runner/fetched-claims`); the
branch then carried a file the main checkout holds untracked, and git refused every land as if someone had edited
it. `land` merges around those copies and drops the files from the merge; `done` unstages them; and both make sure
git ignores the notes folder in the clone's `info/exclude`.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

_IGNORED: set[str] = set()


def _git(cwd: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(['git', *a], cwd=str(cwd), capture_output=True, text=True)


def notes_prefix(c) -> str:
    """[run] notes as a path from the top of the repo ('' when it lies outside it)."""
    p = str(c.run.get('notes') or '').replace('\\', '/').strip('/')
    return '' if not p or os.path.isabs(str(c.run.get('notes'))) or p.startswith('..') else p + '/'


def under(files, prefix: str) -> list[str]:
    return sorted(f for f in files if prefix and f.startswith(prefix))


def keep_notes_ignored(root: Path, prefix: str) -> bool:
    """Add `/<prefix>` to the clone's info/exclude unless git ignores it already. True when it added it."""
    if not prefix or str(root) in _IGNORED:
        return False
    if not _git(root, 'check-ignore', '-q', '--no-index', prefix + 'x').returncode:
        _IGNORED.add(str(root))
        return False
    r = _git(root, 'rev-parse', '--git-common-dir')
    if r.returncode:
        return False
    ex = (root / r.stdout.strip()).resolve() / 'info' / 'exclude'
    try:
        ex.parent.mkdir(parents=True, exist_ok=True)
        old = ex.read_text(encoding='utf-8') if ex.exists() else ''
        ex.write_text(old + ('' if not old or old.endswith('\n') else '\n') + f'/{prefix}\n', encoding='utf-8')
    except OSError:
        return False
    _IGNORED.add(str(root))
    return True


def named(at: Path, ref: str, files, prefix: str) -> str:
    """B1007: for a STOPPED line, the runner files among `files` and the task whose commit on `ref` added each."""
    out = []
    for f in under(files, prefix)[:3]:
        subj = _git(at, 'log', '-1', '--diff-filter=A', '--format=%s', ref, '--', f).stdout.strip()
        tid = subj.split(':', 1)[0].split()[0] if subj else ''
        out.append(f'{f} (the runner\'s own file' + (f', committed by {tid})' if tid else ')'))
    return ('; ' + ', '.join(out)) if out else ''


def staged(cwd: Path, prefix: str) -> list[str]:
    """Files under `prefix` that the index adds or changes against HEAD (what `done` must not commit)."""
    return under(_git(cwd, 'diff', '--cached', '--name-only', '--no-renames', '--diff-filter=AM').stdout.split(), prefix)


def carried(at: Path, ref: str, prefix: str) -> list[str]:
    """Files under `prefix` that `ref` tracks and HEAD in `at` does not: the runner files a branch carries."""
    head = set(_git(at, 'ls-tree', '-r', '--name-only', 'HEAD', '--', prefix).stdout.split())
    return [f for f in _git(at, 'ls-tree', '-r', '--name-only', ref, '--', prefix).stdout.split() if f not in head]


def merge_around(at: Path, files: list[str], merge) -> bool:
    """Run `merge()` (True when it merged) with the live copies of `files` in `at` moved aside, then drop those
    files from the merged commit (kept on disk, untracked, as the runner's) and put the live copies back."""
    aside = []
    for f in files:
        p = at / f
        if p.exists():
            q = p.with_name(p.name + '.b1007-aside')
            os.replace(p, q)
            aside.append((p, q))
    try:
        ok = merge()
        open_merge = not _git(at, 'rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode
        if (ok or open_merge) and files:  # a conflicted merge leaves them out too, so the copies go back untracked
            _git(at, 'rm', '-q', '--cached', '--ignore-unmatch', '--', *files)
            if ok and _git(at, 'diff', '--cached', '--quiet').returncode:
                _git(at, 'commit', '-q', '-m', f'drop the runner\'s own files a task branch carried: {", ".join(files[:6])}')
        return ok
    finally:
        for p, q in aside:
            p.parent.mkdir(parents=True, exist_ok=True)
            os.replace(q, p)
