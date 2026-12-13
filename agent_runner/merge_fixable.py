"""B1126: merge fails the runner can still fix itself, so nobody is asked about them.

A queue entry whose gate fails only on what the shared branch already fails alone waits for main's fix and
merges again (`red_wait`). A first merge left in conflict parks without counting toward the parks that ask a
person: its next attempt starts fresh on the shared branch as it is (`conflict_redo`, `fresh_park`).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from agent_runner import red_main, sched
from agent_runner.join import task_env
from agent_runner import state as S  # S.C: `init` sets it after this import
from agent_runner.state import git, log

FRESH = 'it conflicts with the shared branch and no fix session merged it; it starts again fresh on it: '
RED_POLL = 30  # s: how often a merge held for a red shared branch looks whether the fix has landed


def red_wait(tid: str, branch: str, d: Path, out: str, poll: float | None = None) -> bool:
    """A queue entry whose gate failed (`out`) only on what `branch` alone already fails: the fix for the shared
    branch is filed (once, critical) and this waits until it is no longer open; True then, and the entry is
    queued again as it is, with no repair and nothing asked. False when the failure is the task's own."""
    mine = red_main.fail_lines(out)
    if not mine or not S.C.run['test']:
        return False
    base = git('rev-parse', branch).stdout.strip()
    head = git('rev-parse', 'HEAD', cwd=d).stdout.strip()
    rc, theirs = red_main.base_run(d, base, head, task_env(tid))
    if not rc or not mine <= theirs:
        return False
    fix = red_main.file_fix(base, out)
    if not fix or fix == tid:  # none filed (the plan mid-edit), or the fix itself still failing
        return False
    log(f'{tid}: {base[:10]} fails the gate the same way without it; it waits for {fix} to land, then merges again')
    while red_main.open_fix(branch) == fix:
        time.sleep(RED_POLL if poll is None else poll)
    log(f'{tid}: {fix} is no longer open; merging again')
    return True


def fresh_done() -> dict:
    """{task: when its first conflict was let start again fresh}, from `<notes>/fresh-redo.json`."""
    try:
        d = json.loads(S.C.notes('fresh-redo.json').read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def conflict_redo(tid: str, why: str) -> str:
    """The why of a merge left in conflict: FRESH + why the first time, so its park is not counted (`fresh_park`)
    and the next attempt starts on the shared branch as it is now; a second conflict is asked about as before."""
    seen = fresh_done()
    if why.startswith(FRESH) or seen.get(tid):
        return why
    seen[tid] = time.time()
    try:
        S.C.notes('fresh-redo.json').write_text(json.dumps(seen, indent=1), encoding='utf-8')
    except OSError:
        return why
    return FRESH + why


def fresh_park(tid: str, wip: str, why: str) -> bool:
    """A park for a first conflict (`conflict_redo`) does not count toward the parks that ask a person."""
    if not why.startswith(FRESH):
        return False
    sched.forgive_park(tid, wip)
    log(f'{tid}: parked as {wip} for a conflict; it starts again fresh on the shared branch, nobody is asked yet')
    return True
