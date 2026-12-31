"""F875: the Follow-ups list: the low follow-ups held by [run] followups = "ask" (`sched.followups_held`),
in the snapshot as `followups`: [{id, title}], in plan order. Never separate Needs you items."""
from __future__ import annotations

from agent_runner import plan as P


def followup_rows(ls: list[str], mode: str) -> list[dict]:
    """The open `(follow-up, low)` tasks of TODO.md's lines `ls` when `mode` is "ask" (as sched.followups_held); else []."""
    from agent_runner.plan_concepts import short_title, title_of
    if mode != 'ask':
        return []
    return [{'id': tid, 'title': short_title(title_of(ls[i]))} for _, box, tid, rest, i in P.iter_tasks(ls)
            if box == ' ' and (m := P.PRI_TAG.search(rest)) and m.group(1) == 'low']


def snapshot_rows() -> list[dict]:
    """The list for the main checkout's TODO.md; [] when it cannot be read."""
    from agent_runner import state as S
    try:
        return followup_rows(P.lines(S.C.todo), S.C.run.get('followups', 'auto'))
    except Exception:  # noqa: BLE001 - costs the list, not the snapshot
        return []
