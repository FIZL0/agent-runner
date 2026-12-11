"""F731b (concept K51, part 2): lanes. A lane is a long-lived branch (`lane/<name>`) with its own queue: a task
targets a lane with `| lane: <name>` on its line, merges onto the lane's branch instead of the main branch, and
waits in the lane's queue, not main's. A lane is never synced with main by itself: bringing main's work in is a
person's choice (F731c shows the notice), so nothing here merges main into a lane.

Pure helpers (tests feed them task lines and branch names); `create(root, name)` and `names(root)` touch git."""
from __future__ import annotations

import re
from pathlib import Path

PREFIX = 'lane/'
NAME = re.compile(r'[a-z0-9][a-z0-9._-]*')
FIELD = re.compile(r' \| (?:lane: |branch: `?lane/)`?([^|`\s]+)`?')  # F732: `branch: lane/NAME`, as people read it
OPEN = re.compile(r'^\s*- \[ \] \*\*([A-Z]+\d+[a-z]*)\*\*')


def valid(name: str) -> bool:
    """A lane's name: lower case letters, digits, '.', '_' and '-', not starting with a sign."""
    return bool(NAME.fullmatch(name)) and '..' not in name and not name.endswith(('.', '.lock'))


def branch(name: str) -> str:
    """The git branch of lane `name`."""
    if not valid(name):
        raise ValueError(f'not a lane name: {name!r}')
    return PREFIX + name


def name_of(branch_name: str) -> str:
    """The lane a branch is, or '' when it is no lane."""
    n = branch_name.removeprefix(PREFIX)
    return n if branch_name.startswith(PREFIX) and valid(n) else ''


def lane_of(line: str) -> str:
    """The lane a task line targets ('' for the main branch); read off its first line only."""
    m = FIELD.search(line.split('\n')[0])
    return m.group(1) if m and valid(m.group(1)) else ''


def target(line: str, main: str) -> str:
    """The branch a task's work merges onto: its lane's branch, else the main branch."""
    lane = lane_of(line)
    return branch(lane) if lane else main


def queue(lines: list[str], lane: str = '') -> list[str]:
    """The open task ids in one queue, in plan order: lane '' is the main queue, which holds no lane task."""
    return [m.group(1) for l in lines if (m := OPEN.match(l)) and lane_of(l) == lane]


def queues(lines: list[str]) -> dict[str, list[str]]:
    """Every queue that has an open task: '' (main) and each lane's name."""
    out: dict[str, list[str]] = {}
    for l in lines:
        if m := OPEN.match(l):
            out.setdefault(lane_of(l), []).append(m.group(1))
    return out


def syncs_with_main(lane: str) -> bool:
    """A lane never takes main's work by itself; the person brings it in (concept K51)."""
    return False


def names(root: Path) -> list[str]:
    """The lanes this repo has, by their branches."""
    from agent_runner.gitops import git
    out = git('for-each-ref', '--format=%(refname:short)', 'refs/heads/' + PREFIX, cwd=root).stdout.split()
    return sorted(n for b in out if (n := name_of(b)))


def create(root: Path, name: str, start: str) -> str:
    """Make lane `name`'s branch from `start` (the main branch, usually); an existing lane is kept as it is."""
    from agent_runner.gitops import git
    b = branch(name)
    if name in names(root):
        return b
    r = git('branch', b, start, cwd=root)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or f'git branch {b} failed')
    return b


def landing(tid: str, branch: str) -> str:
    """F732: the branch task `tid` lands on (merge.merge), read off its line in `branch`'s plan with `target`: its
    lane's branch when it targets a lane, else `branch` as is. A lane not made yet is made from `branch` first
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
    """T79: land the tested merge `merged` on lane branch `branch` when no worktree has it out (the main checkout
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
    (None) on a lane's branch is not done on the main plan: it is blocked there, naming the branch it waits on,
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
    """{blocked task: the lane branch it landed on} read off the plan's lines `ls`."""
    from agent_runner import plan as P
    return {tid: m.group(1) for _, box, tid, _, i in P.iter_tasks(ls)
            if box == '~' and (m := WAIT_RE.search(' '.join(P._item_block(ls, i))))}


def settle(main: str) -> list[str]:
    """Tick on the main plan every task blocked by `landed` whose lane branch has merged into `main`, and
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
