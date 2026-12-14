"""B1003: a merge that fails the gate only on what the shared branch already fails on its own.

When main itself is red (a lint error, a failing check), every task merged meanwhile fails the gate on main's
own lines. Such a merge is not the task's fault: it is held, not parked, one critical task is filed to make
main pass again (once, however many merges meet it), and the held merges try again once that task has
landed, without anyone editing their lines.
"""

from __future__ import annotations

import re
import time

from agent_runner import plan as P
from agent_runner.done import gate
from agent_runner import state as S  # S.C and S.ROOT: `init` sets them after this import

RED = 'the shared branch fails the gate on its own: '  # the start of `tested`'s why for such a merge
MARK = 'fails the gate on its own'  # in the filed task's text: how an open one is found again (dedupe)
POLL = 30  # s: how often a held merge looks whether the fix has landed
FAIL_LINE = re.compile(r'\b(error|errors|fail|failed|failure|failing|panicked)\b', re.I)
RUNS: dict[str, tuple[int, set[str]]] = {}  # main commit -> (its gate's exit code, its failing lines)
HELD: dict[str, str] = {}  # task -> the critical task filed to fix main, which it waits for


def fail_lines(out: str) -> set[str]:
    """The lines of a gate's output that say something failed, with numbers blanked (timings, line shifts)."""
    return {re.sub(r'\d+', '#', l.strip()) for l in out.splitlines() if FAIL_LINE.search(l)}


def base_run(d, base: str, head: str, env: dict) -> tuple[int, set[str]]:
    """The gate on `base` alone, run in the merge worktree `d` and put back on `head`: cached per commit."""
    if base not in RUNS:
        S.clean(d)
        if S.git('checkout', '-q', '--detach', base, cwd=d).returncode:
            return 0, set()
        try:
            rc, out = gate(d, full=True, env=env, cmd=S.C.run['test'])
        finally:
            S.clean(d)
            if S.git('checkout', '-q', '--detach', head, cwd=d).returncode:
                S.log(f'could not put the merge worktree back on {head[:10]} after the gate on {base[:10]}')
        RUNS[base] = (rc, fail_lines(out))
    return RUNS[base]


def check(tid: str, d, base: str, out: str, why: str, env: dict) -> str:
    """`why` for a merge that failed the gate with `out`; RED + why when `base` alone fails with every failing
    line the merge had: then a critical task is filed (once) and `tid` is held for it (`HELD`)."""
    mine = fail_lines(out)
    if not mine or not S.C.run['test']:
        return why
    head = S.git('rev-parse', 'HEAD', cwd=d).stdout.strip()
    rc, theirs = base_run(d, base, head, env)
    if not rc or not mine <= theirs:
        return why
    fix = file_fix(base, out)
    if not fix or fix == tid:  # none filed (TODO.md mid-edit), or the fix itself still failing: not held
        return why
    from agent_runner import merge_run
    if merge_run.on():  # F767d: the fix is critical, so first in the queue; main's own failure holds nobody
        S.log(f'{tid}: {base[:10]} fails the gate the same way without it; not its doing, it merges; {fix} fixes main')
        return None
    HELD[tid] = fix
    S.log(f'{tid}: {base[:10]} fails the gate the same way without it; held until {fix or "a fix"} lands, not parked')
    return RED + why


def open_fix(branch: str = '') -> str:
    """The open task filed to make the shared branch pass the gate again, else ''."""
    for _, box, tid, rest, _ in P.iter_tasks(S.plan_text(branch) if branch else P.lines(todo())):
        if box != 'x' and MARK in rest:
            return tid
    return ''


def todo():
    return S.C.todo if S.C.plan_external else S.ROOT / S.plan_rel('TODO.md')


def file_fix(base: str, out: str) -> str:
    """File (and commit) the critical task to make the shared branch pass its gate again, unless one is open."""
    rel = S.plan_rel('TODO.md')
    if tid := open_fix():
        return tid
    if not S.C.plan_external and S.git('status', '--porcelain', '--', rel).stdout.strip():
        return ''  # somebody mid-edit: the next merge that meets it files it
    tail = ' / '.join(sorted(fail_lines(out)))[:300]
    tid = P.add('B', f'make the shared branch pass the gate again: {base[:10]} {MARK}, so every merge fails '
                     f'on it ({tail}). Fix the code or the test on main; the merges held for it go in once this '
                     f'lands', todo=todo(), pri='critical')
    if not S.commit_plan(f'Plan: {tid} to fix the gate, which fails on the shared branch itself', rel):
        S.git('checkout', '-q', '--', rel)
        return ''
    S.note(f'{tid}: filed (critical), the shared branch fails its own gate')
    S.log(f'{tid}: filed (critical): {base[:10]} fails the gate on its own')
    return tid


def held(why: str | None) -> bool:
    return bool(why) and why.startswith(RED)


def hold(tid: str, branch: str) -> int:
    """Wait, outside the merge lock, while `tid` is held for the fix of a red shared branch: until that task is
    no longer open (landed, or dropped), then the merge tries again. 1 when it was held (that try is not
    counted), else 0."""
    if tid not in HELD:
        return 0
    fix = HELD[tid]
    while open_fix(branch) == fix:
        time.sleep(POLL)
    HELD.pop(tid, None)
    S.log(f'{tid}: {fix} is no longer open; merging again')
    return 1
