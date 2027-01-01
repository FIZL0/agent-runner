"""B1370: a draft of a task's own work left in the main checkout (staged or not) is not a person's edit.

Before a merge, when every dirty file in the main checkout is one task/<ID> changes, and each is either new
on that branch only or close to the branch's version of it, the edits are saved to
<notes>/<ID>-stale-staged.patch, cleared, and the merge goes on. Anything else (a real human edit) is left
alone and keeps holding the merge as before.
"""
import difflib
import os
from pathlib import Path

CLOSE = 0.8  # difflib ratio at or above which a dirty file counts as a draft of the branch's version


def dirty(git) -> list[str]:
    """Files edited, staged or new (not ignored) in the checkout `git` runs in."""
    out = set(git('diff', '--name-only', 'HEAD').stdout.split())
    out |= set(git('diff', '--cached', '--name-only').stdout.split())
    out |= set(git('ls-files', '--others', '--exclude-standard').stdout.split())
    return sorted(out)


def _show(git, ref: str, path: str) -> str | None:
    r = git('show', f'{ref}:{path}')
    return r.stdout if r.returncode == 0 else None


def drafts(git, root: Path, ref: str) -> list[str] | None:
    """The dirty files when all of them look like a draft of `ref`'s work, else None."""
    files = dirty(git)
    if not files:
        return None
    changed = set(git('diff', '--name-only', f'HEAD...{ref}').stdout.split())
    for f in files:
        if f not in changed:
            return None
        theirs = _show(git, ref, f)
        if theirs is None:
            return None  # the branch deletes it: not a draft we can tell
        try:
            mine = (root / f).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            return None
        if difflib.SequenceMatcher(None, mine, theirs, autojunk=False).ratio() < CLOSE:
            return None
    return files


def clear_drafts(tid: str, ref: str, git, root: Path, notes: Path, log=print) -> list[str]:
    """Save and clear a draft of `ref`'s work from the checkout; the files cleared ([] when none or not a draft)."""
    files = drafts(git, root, ref)
    if not files:
        return []
    new = [f for f in files if _show(git, 'HEAD', f) is None]
    git('add', '-N', '--', *[f for f in new if git('ls-files', '--error-unmatch', f).returncode])
    patch = git('diff', '--binary', 'HEAD', '--', *files).stdout
    notes.mkdir(parents=True, exist_ok=True)
    name = notes / f'{tid}-stale-staged.patch'
    name.write_text(patch, encoding='utf-8')
    git('reset', '-q', 'HEAD', '--', *files)
    old = [f for f in files if f not in new]
    if old:
        git('checkout', 'HEAD', '--', *old)
    for f in new:
        try:
            os.remove(root / f)
        except OSError:
            pass
    log(f'{tid}: the main checkout held a draft of its own work ({", ".join(files[:6])}); saved to {name} '
        f'and cleared so the merge can go on')
    return files
