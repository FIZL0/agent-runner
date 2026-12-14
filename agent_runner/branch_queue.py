"""F731b (concept K51, part 2): long-lived branches. A long-lived branch (`lane/<name>`) has its own queue: a task
targets it with `| branch: lane/<name>` on its line, merges onto that branch instead of the main branch, and
waits in its queue, not main's. Such a branch is never synced with main by itself: bringing main's work in is a
person's choice (the branch notice shows it), so nothing here merges main into it.

Pure helpers (tests feed them task lines and branch names); `create(root, name)` and `names(root)` touch git."""
from __future__ import annotations

import re
from pathlib import Path

PREFIX = 'lane/'
NAME = re.compile(r'[a-z0-9][a-z0-9._-]*')
FIELD = re.compile(r' \| (?:lane: |branch: `?lane/)`?([^|`\s]+)`?')  # `branch: lane/NAME`, as people read it
OPEN = re.compile(r'^\s*- \[ \] \*\*([A-Z]+\d+[a-z]*)\*\*')


def valid(name: str) -> bool:
    """A branch's name: lower case letters, digits, '.', '_' and '-', not starting with a sign."""
    return bool(NAME.fullmatch(name)) and '..' not in name and not name.endswith(('.', '.lock'))


def branch_ref(name: str) -> str:
    """The git branch named `name`."""
    if not valid(name):
        raise ValueError(f'not a branch name: {name!r}')
    return PREFIX + name


def name_of(branch_name: str) -> str:
    """The name of a long-lived branch, or '' when it is not one."""
    n = branch_name.removeprefix(PREFIX)
    return n if branch_name.startswith(PREFIX) and valid(n) else ''


def branch_of(line: str) -> str:
    """The long-lived branch a task targets ('' for the main branch); read off its first line only."""
    m = FIELD.search(line.split('\n')[0])
    return m.group(1) if m and valid(m.group(1)) else ''


def target(line: str, main: str) -> str:
    """The branch a task's work merges onto: its own branch, else the main branch."""
    name = branch_of(line)
    return branch_ref(name) if name else main


def queue(lines: list[str], name: str = '') -> list[str]:
    """The open task ids in one queue, in plan order: '' is the main queue, which holds no branch task."""
    return [m.group(1) for l in lines if (m := OPEN.match(l)) and branch_of(l) == name]


def queues(lines: list[str]) -> dict[str, list[str]]:
    """Every queue that has an open task: '' (main) and each branch's name."""
    out: dict[str, list[str]] = {}
    for l in lines:
        if m := OPEN.match(l):
            out.setdefault(branch_of(l), []).append(m.group(1))
    return out


def syncs_with_main(name: str) -> bool:
    """A long-lived branch never takes main's work by itself; the person brings it in (concept K51)."""
    return False


def names(root: Path) -> list[str]:
    """The long-lived branches this repo has."""
    from agent_runner.gitops import git
    out = git('for-each-ref', '--format=%(refname:short)', 'refs/heads/' + PREFIX, cwd=root).stdout.split()
    return sorted(n for b in out if (n := name_of(b)))


def create(root: Path, name: str, start: str) -> str:
    """Make branch `name` from `start` (the main branch, usually); an existing one is kept as it is."""
    from agent_runner.gitops import git
    b = branch_ref(name)
    if name in names(root):
        return b
    r = git('branch', b, start, cwd=root)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or f'git branch {b} failed')
    return b


def landing(tid: str, branch: str) -> str:
    """F732: the branch task `tid` lands on (merge.merge), read off its line in `branch`'s plan with `target`: its
    own branch when it targets one, else `branch` as is. A branch not made yet is made from `branch` first
    (`create`), so its work never lands on the main branch."""
    from agent_runner import plan as P
    from agent_runner.state import log, plan_text, ROOT
    ls = plan_text(branch)
    to = target(next((ls[i] for _, _, t, _, i in P.iter_tasks(ls) if t == tid), ''), branch)
    if to != branch and name_of(to) not in names(ROOT):
        create(ROOT, name_of(to), branch)
        log(f'{tid}: made branch {to} from {branch}')
    return to


WAITS = 'landed on branch {b}, waits for that branch to merge into the main branch'
WAIT_RE = re.compile(r'landed on branch (lane/[a-z0-9][a-z0-9._-]*), waits for that branch to merge')


def move_out(branch: str, merged: str, git) -> str | None:
    """T79: land the tested merge `merged` on long-lived branch `branch` when no worktree has it out (the main checkout
    stays on its own branch): a fast-forward of the ref. None when it moved; 'conflict' when the branch got
    commits the merge lacks (the caller builds it again on top); a why when `branch` is out somewhere (git's
    own `git` callable reads the repo)."""
    out = [l.split(' ', 1)[1] for l in git('worktree', 'list', '--porcelain').stdout.splitlines() if l.startswith('branch ')]
    if 'refs/heads/' + branch in out:
        return f'branch {branch} is out in another worktree; land it there'
    old = git('rev-parse', '-q', '--verify', 'refs/heads/' + branch).stdout.strip()
    if old and git('merge-base', '--is-ancestor', old, merged).returncode:
        return 'conflict'
    if git('update-ref', 'refs/heads/' + branch, merged, *([old] if old else [])).returncode:
        return 'conflict'
    return None


def landed(tid: str, branch: str, why):
    """F732: after merge.merge's tries onto `branch`; `why` is their result, passed back as is. A task that landed
    (None) on a long-lived branch is not done on the main plan: it is blocked there, naming the branch it waits on,
    until that branch merges into the main branch (`settle` ticks it then)."""
    if why is None and name_of(branch):
        from agent_runner import plan as P
        from agent_runner.state import commit_plan, log, plan_rel, ROOT
        rel = plan_rel('TODO.md')
        try:
            P.block(tid, WAITS.format(b=branch), todo=ROOT / rel, after=[])
            commit_plan(f'Plan: {tid} landed on branch {branch}; blocked until it merges', rel)
        except (SystemExit, OSError) as e:
            log(f'{tid}: landed on branch {branch}, but the main plan could not mark it blocked: {e}')
    return why


def waiting(ls: list[str]) -> dict[str, str]:
    """{blocked task: the branch it landed on} read off the plan's lines `ls`."""
    from agent_runner import plan as P
    return {tid: m.group(1) for _, box, tid, _, i in P.iter_tasks(ls)
            if box == '~' and (m := WAIT_RE.search(' '.join(P._item_block(ls, i))))}


def settle(main: str) -> list[str]:
    """Tick on the main plan every task blocked by `landed` whose branch has merged into `main`, and
    asks each linked repo (`land.land_linked`) to land its branch of the same name: the ids ticked."""
    from agent_runner import plan as P
    from agent_runner.state import commit_plan, git, log, plan_rel, plan_text, ROOT
    from agent_runner import land
    out, asked = [], set()
    for tid, b in waiting(plan_text(main)).items():
        if git('merge-base', '--is-ancestor', b, main, cwd=ROOT).returncode == 0:
            rel = plan_rel('TODO.md')
            P.tick(tid, todo=ROOT / rel)
            if b not in asked:  # F731e: a linked repo's branch of the same name is asked to land too
                asked.add(b)
                land.land_linked(b, land.linked_repos(), ROOT / rel)
            commit_plan(f'Plan: {tid} done, branch {b} merged into {main}', rel)
            log(f'{tid}: branch {b} merged into {main}; ticked')
            out.append(tid)
    return out
