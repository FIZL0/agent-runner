"""F818: landed commits on the shared branch that its remote lacks are the runner's to publish, not a person's.

A task's outcome card that only says the shared branch has unpushed commits ('Publish main's 3 unpushed
commits') never stays under Needs you: while the branch is ahead of its remote, a release task is queued (one
open release is enough) and the card closes; once the branch is in sync (pushed by hand, by a run, or by the
release), the card closes too. Before this a card sat as 'Do this' for a day after main was pushed.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path

CARD = re.compile(r'unpushed commit|commits? (?:are |is )?not pushed|(?:publish|push) (?:the )?(?:main|master|shared branch)'
                  r'|main is ahead|ahead of (?:origin|the remote)', re.I)

_add_release = None  # tests swap in a fake: () -> the release id queued ('' none)


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(['git', *args], cwd=root, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def about_unpushed(r: dict) -> bool:
    """Is the outcome `r` about unpushed commits on the shared branch alone?"""
    text = ' '.join(str(r.get(k) or '') for k in ('question', 'next', 'leftover', 'note', 'asked'))
    return bool(CARD.search(text))


def branch_of(c, root: Path) -> str:
    if b := getattr(c, 'master_branch', None):
        return b
    head = _git(root, 'symbolic-ref', '-q', '--short', f'refs/remotes/{_remote(c)}/HEAD').stdout.strip()
    return head.split('/', 1)[1] if '/' in head else 'main'


def _remote(c) -> str:
    try:
        return c.push_remote or 'origin'
    except Exception:  # noqa: BLE001 - a broken config reads as the usual remote
        return 'origin'


def ahead(root: Path, branch: str, remote: str = 'origin') -> int | None:
    """Commits `branch` has that `remote`'s copy (as last fetched) lacks; None when either is unknown."""
    ref = f'refs/remotes/{remote}/{branch}'
    for r in (ref, f'refs/heads/{branch}'):
        if _git(root, 'rev-parse', '--verify', '-q', r).returncode:
            return None
    out = _git(root, 'rev-list', '--count', f'{ref}..refs/heads/{branch}').stdout.strip()
    return int(out) if out.isdigit() else None


def _queue_release(c) -> str:
    if _add_release is not None:
        return _add_release() or ''
    from agent_runner import state as S
    if c is not S.C:
        return ''  # another project's runner queues its own release
    from agent_runner import plan as P
    try:
        return P.open_release(P.lines(c.todo)) or P.add_release(c.todo)
    except (SystemExit, Exception):  # noqa: BLE001 - the card stays when nothing could be queued
        return ''


def settle(c, files, done: set, root: Path | None = None) -> list[str]:
    """Close each landed outcome card about unpushed commits the runner handles: in sync, or a release queued.
    The ids closed."""
    from agent_runner import outcome
    root = root or c.root
    n = None
    closed = []
    for f in files:
        tid = f.stem
        if tid == outcome.HAND or tid not in done:
            continue
        r = outcome._read(c, tid)
        if not r or not about_unpushed(r):
            continue
        if n is None:
            n = ahead(root, branch_of(c, root), _remote(c))
            if n is None:
                return closed  # no remote copy to compare with: the card stays
        if n:
            rel = _queue_release(c)
            if not rel:
                continue
            why = f'the runner publishes the {n} unpushed commit{"s" * (n != 1)} with the release {rel}'
        else:
            why = 'the shared branch is in sync with its remote: nothing left to publish'
        try:
            c.notes('outcome-history', f'{tid}.json').write_text(json.dumps({**r, 'why': why, 'at': time.time()}),
                                                                 encoding='utf-8')
        except (OSError, AttributeError):
            pass
        outcome.close(outcome.item_id(tid), c)
        closed.append(tid)
    return closed
