"""B1126: merge fails the runner can still fix itself, so nobody is asked about them.

(A gate failing only as the shared branch fails alone waits for its fix: F790's red_queue does that.) A first merge left in conflict parks without counting toward the parks that ask a
person: its next attempt starts fresh on the shared branch as it is (`conflict_redo`, `fresh_park`).
"""

from __future__ import annotations

import json
import time

from agent_runner import sched
from agent_runner import state as S  # S.C: `init` sets it after this import
from agent_runner.state import log

FRESH = 'it conflicts with the shared branch and no fix session merged it; it starts again fresh on it: '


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
    if why.startswith(FRESH) or seen.get(tid) and not tid.startswith('V'):  # F813: a release always redoes fresh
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
