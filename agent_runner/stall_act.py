"""B907: a session that stays stalled past a limit is ended and its task blocked with a Needs-you reason,
so an in-order branch and the tasks that wait on it are never held silently. Each step is logged."""
from __future__ import annotations

import time
from contextlib import ExitStack

from agent_runner import plan as P, plansync, plat
from agent_runner.state import C, commit_plan, git, log, MERGE, plan_rel, ROOT

ACT_AFTER = 2  # stall periods a session may stay stalled after it was said to be, before the run acts


def watch(run, n: int, why: str, now: float | None = None) -> bool:
    """The slot's session looks stalled (`why`): note since when, and once it has been for ACT_AFTER stall
    periods, end it and queue its task's block. True when it acted."""
    now = time.time() if now is None else now
    since = run.__dict__.setdefault('stall_since', {})
    pid, sid = run.procs[n][0], run.procs[n][1]
    first = since.setdefault(sid, now)
    if now - first < ACT_AFTER * run.stall:
        return False
    tid = run.running[n][0]
    since.pop(sid, None)
    log(f'slot {n}: {tid} stalled for {int((now - first) // 60)} min since it was said ({why}); ending its session '
        f'and blocking it so the tasks after it go on')
    plat.terminate(pid)
    run.__dict__.setdefault('stall_block', set()).add(tid)
    return True


def clear(run, sid: str) -> None:
    """The session moved again: its stall clock starts over."""
    if run.__dict__.get('stall_since', {}).pop(sid, None) is not None:
        log(f'session {sid[:8]} moves again; its stall clock starts over')


def block_pending(run) -> None:
    """Block each task whose stalled session the run ended, once its slot is free and MERGE is too."""
    left = run.__dict__.get('stall_block', set())
    for tid in sorted(left):
        if any(t[0] == tid for t in run.running.values()):
            continue  # its session is not reaped yet
        if block_stalled(tid, run.branch):
            left.discard(tid)
            log(f'{tid} blocked: its session stalled and was ended')
        elif tid not in (said := run.__dict__.setdefault('stall_block_said', set())):
            said.add(tid)
            log(f'{tid}: its block waits for the plan to be free (a merge, or edits in TODO.md); tried each tick')


WHY = 'CONFIRM: Look at why its session stalled (no activity), then unblock it to run again.'


def block_stalled(tid: str, branch: str) -> bool:
    """Block `tid` in the main checkout's plan and commit it. True when blocked, or no longer open (nothing to do)."""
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
        P.block(tid, WHY, todo=ROOT / rel, after=[])
        if not commit_plan(f'Plan: block {tid}, its session stalled', rel):
            if not C.plan_external:
                git('checkout', '-q', '--', rel)
            return False
        return True
    finally:
        hold.close()
        MERGE.release()
