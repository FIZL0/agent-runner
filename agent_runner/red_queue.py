"""F790: a gate that fails on the shared branch itself must not park every task the merge queue gates.

When an entry's gate fails, its failing tests are run on the shared branch alone first. If they fail there
too, it is not the task's doing: one critical fix task is filed on the shared branch's plan (deduped by test
name, never on a task branch), the person gets a push, and the entry waits outside the queue until that fix
is no longer open, then goes back in. Nothing is parked, and no repair session is spent on it.

Also: a follow-up a session filed on a branch that is then parked (`carry_filed`) is copied to the shared
branch's plan, so it is not lost with the branch.
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

from agent_runner import plan as P, plat
from agent_runner import park_why, red_main
from agent_runner import state as S

POLL = 30  # s: how often a held entry looks whether its fix has closed
WAITING: dict[str, str] = {}  # task -> the fix task it waits for (for the log and tests)
RETRY = '(the branch moved)'  # B1335: `check`'s answer when the gate's red base was fixed since: requeue at once


def failing_names(out: str) -> list[str]:
    """The test names `[run] failures` finds in a gate's output, else []."""
    rx = S.C.run['failures']
    return sorted(set(re.findall(rx, out, re.M))) if rx else []


def gate_names(out: str) -> list[str]:
    """B1168: the suites the gate's own loop names 'FAILED or timed out: X' (park_why reads the same), else []."""
    return sorted(set(m.rstrip('.;,') for m in re.findall(park_why.GATE_FAILED, out)))


def rerun_alone(names: list[str], branch: str, d, env: dict) -> bool:
    """Each named suite run alone on `branch` (checked out in `d`): True when every one fails there too."""
    for n in names:
        if not (Path(d) / n).is_file():
            return False
        cmd = f'{plat.quote(sys.executable)} {plat.quote(n)}'
        rc, _ = S.hook(f'{n} on {branch} alone', cmd, d, env)
        if not rc:
            return False
    return True


def fails_on_branch(d, branch: str, out: str, env: dict) -> tuple[bool, list[str]]:
    """Run, in worktree `d` checked out at the shared `branch` alone, what failed in `out`: `[run] retest` of the
    failing names when it can, else the whole `[run] test` (its failing lines compared). Puts `d` back where it
    was. (whether it fails there the same way, the failing test names)."""
    names = failing_names(out)
    head = S.git('rev-parse', 'HEAD', cwd=d).stdout.strip()
    S.clean(d)
    if S.git('checkout', '-q', '--detach', branch, cwd=d).returncode:
        return False, names
    try:
        if names and S.C.run['retest']:
            cmd = S.C.run['retest'].replace('{names}', ' '.join(map(plat.quote, names)))
            rc, said = S.hook(f'the retest of {", ".join(names)} on {branch} alone', cmd, d, env)
            return bool(rc) and set(names) <= set(failing_names(said)), names
        suites = gate_names(out)
        if not S.C.run['failures'] and suites and all(n.endswith('.py') for n in suites):
            return rerun_alone(suites, branch, d, env), suites
        if not S.C.run['test']:
            return False, names
        rc, said = S.hook(f'the gate on {branch} alone', S.C.run['test'], d, env)
        mine = red_main.fail_lines(out)
        return bool(rc) and bool(mine) and mine <= red_main.fail_lines(said), names
    finally:
        S.clean(d)
        S.git('checkout', '-q', '--detach', head, cwd=d)


def open_tasks() -> list[tuple[str, str]]:
    """(id, text) of each open task on the shared branch's plan (the main checkout's, or the plan's clone)."""
    return [(tid, rest) for _, box, tid, rest, _ in P.iter_tasks(P.lines(red_main.todo())) if box != 'x']


def file_fix(names: list[str], branch: str, out: str, tid: str) -> str:
    """`_file_fix` holding LANDING (T223): it commits in the main checkout, and a merge landing there at the same
    time (another queued task) left the plan looking mid-edit or held git's index lock, so the fix was not filed
    and the entry was parked instead of held."""
    with S.LANDING:
        return _file_fix(names, branch, out, tid)


def _file_fix(names: list[str], branch: str, out: str, tid: str) -> str:
    """The open critical task that fixes these failing tests on the shared branch: an open one that names one of
    them (or, with no names, `red_main`'s), else a new one filed and committed on the shared branch's plan."""
    if not names:
        return red_main.file_fix(S.git('rev-parse', branch).stdout.strip(), out)
    for t, rest in open_tasks():
        if red_main.MARK in rest and any(f'`{n}`' in rest for n in names):  # a fix filed for these tests only
            return t
    rel = S.plan_rel('TODO.md')
    if not S.C.plan_external and S.git('status', '--porcelain', '--', rel).stdout.strip():
        return ''  # somebody mid-edit: the next failing gate files it
    base = S.git('rev-parse', branch).stdout.strip()
    shown = ', '.join(f'`{n}`' for n in names)
    fix = P.add('B', f'make {shown} pass again: {"it fails" if len(names) == 1 else "they fail"} on the shared '
                     f'branch itself ({base[:10]}, {red_main.MARK}), so every merge fails its gate; found by '
                     f'{tid}\'s gate. Fix the code or the test on main (it may depend on the date); the merges '
                     f'waiting for it go in once this lands | test: {names[0]}',
                todo=red_main.todo(), pri='critical')
    if not S.commit_plan(f'Plan: {fix} to fix {", ".join(names)}, which fail on the shared branch itself', rel):
        S.git('checkout', '-q', '--', rel)
        return ''
    S.note(f'{fix}: filed (critical): {", ".join(names)} fail on {branch} itself')
    S.log(f'{fix}: filed (critical): {", ".join(names)} fail on {branch} ({base[:10]}) itself')
    push(f'{", ".join(names)} fail on {branch} itself; {fix} is filed to fix it, the merges wait for it')
    return fix


def push(line: str) -> None:
    """A push to the person's home screen app; nothing when no device has notifications on."""
    try:
        from agent_runner import web_push
        from agent_runner.home import config_dir
        web_push.notify(line, [S.C.notes(web_push.FILE), config_dir() / f'home-{web_push.FILE}'])
    except Exception as e:  # noqa: BLE001 - a push that fails never stops the merge
        S.log(f'could not push "{line[:80]}": {e!r}')


def check(tid: str, branch: str, d, out: str, base: str = '') -> str:
    """The fix `tid`'s failed gate waits for, when what failed in `out` fails on `branch` alone too, else ''.
    Not when `tid` is that fix itself (its own gate failing goes to a repair as any other).
    B1335: `base`, the branch tip the gate ran on: when the branch has moved since and passes now, RETRY (the
    gate ran on a red tip whose fix has landed: it goes back in the queue, not to a repair or parked)."""
    from agent_runner.slots import merge_env
    for _ in range(3):  # B1255: a branch that moved while it ran (a fix landing) is checked again on its new tip
        tip = S.git('rev-parse', branch).stdout.strip()
        red, names = fails_on_branch(d, branch, out, merge_env())
        if not red or S.git('rev-parse', branch).stdout.strip() == tip:
            break
    if not red:
        if base and S.git('rev-parse', branch).stdout.strip() != base and moved_fixed(base, branch, d, out):
            S.log(f'{tid}: its gate ran on {branch} at {base[:10]}, which failed it on its own; {branch} has '
                  f'moved since and passes now: back in the merge queue, not parked')
            return RETRY
        return ''
    fix = file_fix(names, branch, out, tid)
    if not fix or fix == tid:
        return ''
    S.log(f'{tid}: {", ".join(names) or "its gate"} fails on {branch} without it too; not its doing: it waits '
          f'for {fix} and goes back in the merge queue once that lands, not parked')
    S.note(f'{tid}: held for {fix} (the shared branch fails the same tests on its own)')
    return fix


def moved_fixed(base: str, branch: str, d, out: str) -> bool:
    """B1335: whether what failed in `out` fails on `base` (the gate's old tip) alone too."""
    from agent_runner.slots import merge_env
    red, _ = fails_on_branch(d, base, out, merge_env())
    return red


def mains_own_said(text: str, branch: str) -> list[str] | None:
    """B1170: the tests a repair session's answer names as the shared branch's own failure: its last `MAIN:` line
    (names, maybe none), or [] for a last line saying '<branch>'s own'; None when it says neither."""
    from agent_runner.flake_marker import marker_line
    from agent_runner.merge import flake_names
    tail = [l for l in text.rstrip().splitlines()[-5:] if l.strip()]
    for l in reversed(tail):
        if (m := marker_line('MAIN', l)) is not None:
            return flake_names(m) if m.strip() else []
    if tail and re.search(rf"\b(?:{re.escape(branch)}|main)['’]s own\b", tail[-1], re.I):
        return []
    return None


def said_mains_own(tid: str, branch: str, out: str, why: str) -> str:
    """The fix `tid` waits for when its repair session committed nothing and said the failure is `branch`'s own
    (fixer.log ends with its answer), filed or reused as a red main's; else ''."""
    if 'committed nothing' not in why:
        return ''
    try:
        text = S.C.notes('fixer.log').read_text(encoding='utf-8', errors='replace').rsplit('\n=== ', 1)[-1]
    except OSError:
        return ''
    names = mains_own_said(text, branch)
    if names is None:
        return ''
    fix = file_fix(names or failing_names(out), branch, out, tid)
    if not fix or fix == tid:
        return ''
    S.log(f'{tid}: its repair session says the failure is {branch}\'s own; it waits for {fix} and goes back in '
          f'the merge queue once that lands, not parked')
    S.note(f'{tid}: held for {fix} (its repair session says {branch} fails on its own)')
    return fix


def is_open(fix: str, branch: str) -> bool:
    return any(t == fix and box != 'x' for _, box, t, _, _ in P.iter_tasks(S.plan_text(branch)))


def wait_fix(tid: str, fix: str, branch: str, poll: float | None = None) -> None:
    """Wait until `fix` is no longer open on `branch` (landed, or dropped)."""
    if fix == RETRY:
        return
    WAITING[tid] = fix
    try:
        while is_open(fix, branch):
            time.sleep(POLL if poll is None else poll)
    finally:
        WAITING.pop(tid, None)
    S.log(f'{tid}: {fix} is no longer open; back in the merge queue')


def carry_filed(tid: str, ref: str, branch: str) -> list[str]:
    """Copy each open task that `ref` (a branch about to be parked) added to its plan, and the shared branch's
    plan lacks, onto the shared branch's plan: a follow-up filed there (a repair session's fix) must not be lost
    with the branch. The new ids, [] when none (or the plan is mid-edit)."""
    rel = S.plan_rel('TODO.md')
    if S.C.plan_external:
        return []  # one plan for every branch: what a session filed is on it already
    mb = S.git('merge-base', ref, branch).stdout.strip()
    if not mb:
        return []

    def tasks(rev: str) -> dict[str, str]:
        r = S.git('show', f'{rev}:{rel}')
        return {t: rest for _, box, t, rest, _ in P.iter_tasks(r.stdout.splitlines()) if box != 'x'} \
            if r.returncode == 0 else {}

    before, after = tasks(mb), tasks(ref)
    main_text = '\n'.join(S.plan_text(branch))
    new = [(t, rest) for t, rest in after.items()
           if t not in before and t != tid and f'**{t}**' not in main_text and rest.strip() not in main_text]
    if not new or S.git('status', '--porcelain', '--', rel).stdout.strip():
        return []
    out = []
    for t, rest in new:
        kind = re.match(r'[A-Z]+', t)
        pri = m.group(1) if (m := P.PRI_TAG.search(rest)) else None
        out.append(P.add(kind.group(0) if kind else 'B', f'{rest.strip()} (filed as {t} on task/{tid}, parked)',
                         todo=red_main.todo(), pri=pri))
    if not S.commit_plan(f'Plan: {", ".join(out)}, filed on task/{tid} before it was parked', rel):
        S.git('checkout', '-q', '--', rel)
        return []
    S.log(f'{tid}: {", ".join(f"{t} (was {o})" for t, (o, _) in zip(out, new))} filed on its branch; '
          f'copied to the shared plan, as the branch is parked')
    return out
