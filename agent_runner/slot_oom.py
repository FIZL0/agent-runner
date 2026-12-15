"""F810: a slot session runs in a memory scope of its own (`plat.slot_scope`, capped at [run] slot_memory_share
of RAM), so a memory hog is killed alone instead of the run. When a slot ends, `ended` reads how its scope ended
(`plat.scope_result`): a session killed for memory resumes like a cut-off one; the second kill blocks the task
with its peak in the reason."""
from __future__ import annotations

import json
import os
import time
from contextlib import ExitStack
from pathlib import Path

from agent_runner import plat

OOM_MAX = 2  # kills for memory before the task is blocked


def unit_file(n: int) -> Path:
    from agent_runner.state import C
    return C.notes(f'slot{n}.scope')


def scoped(n: int, argv: list[str]) -> list[str]:
    """`argv` run in slot `n`'s memory scope; the scope's name is kept for `ended`. `argv` unchanged with no
    cap set, or where scopes are not to be had."""
    from agent_runner.state import C
    if plat.WINDOWS or not isinstance(n, int):
        return argv
    f = unit_file(n)
    f.unlink(missing_ok=True)
    share = C.run.get('slot_memory_share', 0.5)
    if not (cap := plat.slot_memory_max(float(share or 0))):
        return argv
    unit = f'agent-runner-slot{n}-{os.getpid()}-{int(time.time())}'
    if not (pre := plat.slot_scope(unit, cap)):
        return argv
    f.write_text(unit, encoding='utf-8')
    return [*pre, *argv]


def count_file(tid: str) -> Path:
    from agent_runner.state import C
    return C.notes(f'{tid}.oom')


def ended(n: int, tid: str) -> tuple[str, str] | None:
    """How slot `n`'s scope ended, for task `tid`: None when it was not killed for memory, else ('resume', why)
    or, at the OOM_MAX-th kill, ('block', why)."""
    f = unit_file(n)
    try:
        unit = f.read_text(encoding='utf-8').strip()
    except OSError:
        return None
    f.unlink(missing_ok=True)
    if not unit or not (why := plat.oom_reason(plat.scope_result(unit))):
        return None
    c = count_file(tid)
    try:
        seen = json.loads(c.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        seen = []
    seen.append(why)
    c.write_text(json.dumps(seen), encoding='utf-8')
    return ('block', why) if len(seen) >= OOM_MAX else ('resume', why)


def block_line(tid: str, why: str) -> str:
    return (f'DECIDE: {tid} was {why} {OOM_MAX} times: give it less to do, raise slot memory in Settings, '
            f'or drop it; `plan unblock {tid}` starts it again.')


def block(tid: str, why: str, branch: str) -> bool:
    """Block `tid` on a person for its memory kills, committed as `block_parked` does. False when it could not
    now (the MERGE turn busy, TODO.md edited)."""
    from agent_runner import plan as P, plansync
    from agent_runner.state import C, commit_plan, git, MERGE, plan_rel, ROOT
    if not MERGE.acquire(blocking=False):
        return False
    hold = ExitStack()
    try:
        if C.plan_external:
            hold.enter_context(plansync.locked(C))
            plansync.pull(C, force=True)
        rel = plan_rel('TODO.md')
        if not C.plan_external and (git('status', '--porcelain', '--', rel).stdout.strip() or branch and
                                    git('branch', '--show-current').stdout.strip() != branch):
            return False
        if tid not in P.open_ids(P.lines(ROOT / rel)):
            return True
        P.block(tid, block_line(tid, why), todo=ROOT / rel, after=[])
        if not commit_plan(f'Plan: block {tid}, killed for memory {OOM_MAX} times', rel):
            if not C.plan_external:
                git('checkout', '-q', '--', rel)
            return False
        count_file(tid).unlink(missing_ok=True)
        return True
    finally:
        hold.close()
        MERGE.release()
