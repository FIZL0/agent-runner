"""F731a (concept K51, part 1): the branches list. Every in-progress branch of the project (task/*, wip/*, pr/*,
leftover/* and the other branches people keep, lanes among them) with who owns it: a task, a session or a person.

`rows(refs, worktrees, main)` is pure (tests feed it); `read(root)` gathers git's refs and worktrees; `main(argv)` is
`./run branches` (`--json` for a machine)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ID = re.compile(r'[A-Z]+\d+[a-z]*')
KINDS = {'task/': 'task', 'wip/': 'parked', 'pr/': 'pull request', 'leftover/': 'left over', 'lane/': 'lane'}


def _session(path: str) -> str:
    """The session working in a worktree: a slot's own name (s3 -> 'slot 3'), else the folder."""
    name = Path(path).name
    return f'slot {name[1:]}' if re.fullmatch(r's\d+', name) else f'session in {path}'


def row(branch: str, author: str, worktree: str = '') -> dict:
    """One branch: its kind, the task it belongs to (if any) and its owner in words."""
    kind = next((k for p, k in KINDS.items() if branch.startswith(p)), 'branch')
    rest = branch.split('/', 1)[1] if kind != 'branch' else ''
    m = ID.match(rest) if kind not in ('branch', 'lane') else None
    task = m.group(0) if m else ''
    if worktree:
        owner = _session(worktree)
    elif task:
        owner = f'task {task}'
    else:
        owner = author or 'unknown'
    return {'branch': branch, 'kind': kind, 'task': task, 'owner': owner,
            'by': 'session' if worktree else ('task' if task else 'person'), 'worktree': worktree}


def rows(refs: list[tuple[str, str]], worktrees: dict[str, str], main: str) -> list[dict]:
    """refs: (branch, last author); worktrees: branch -> path; the main branch is not in progress, so it is left out."""
    out = [row(b, a, worktrees.get(b, '')) for b, a in refs if b != main]
    return sorted(out, key=lambda r: (r['kind'] == 'branch', r['kind'], r['branch']))


def read(root: Path) -> tuple[list[tuple[str, str]], dict[str, str]]:
    from agent_runner.gitops import git
    refs = []
    for l in git('for-each-ref', '--format=%(refname:short)\t%(authorname)', 'refs/heads', cwd=root).stdout.splitlines():
        b, _, a = l.partition('\t')
        if b:
            refs.append((b, a))
    wts, path = {}, ''
    for l in git('worktree', 'list', '--porcelain', cwd=root).stdout.splitlines():
        if l.startswith('worktree '):
            path = l.removeprefix('worktree ')
        elif l.startswith('branch refs/heads/'):
            wts[l.removeprefix('branch refs/heads/')] = path
    return refs, wts


def text(rs: list[dict]) -> str:
    if not rs:
        return 'No branches in progress.'
    w = max(len(r['branch']) for r in rs)
    k = max(len(r['kind']) for r in rs)
    return '\n'.join(f"{r['branch']:<{w}}  {r['kind']:<{k}}  {r['owner']}" for r in rs)


def main(argv: list[str]) -> int:
    from agent_runner import state
    from agent_runner.state import default_branch
    if any(a not in ('--json',) for a in argv):
        print('usage: run branches [--json]', file=sys.stderr)
        return 2
    state.init()
    root = state.ROOT
    rs = rows(*read(root), default_branch())
    print(json.dumps(rs, indent=1) if '--json' in argv else text(rs))
    return 0
