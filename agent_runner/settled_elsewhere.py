"""BUG9: a Needs you question about another project's item that was settled in that project.

A control session here can ask about another project's task ('opentennis F20 …'); once that task is done, dropped or
gone in that project's own plan (settled in its own control session), the question here is moot. `settled` says so,
and the run page's Needs you leaves such a question out."""
from __future__ import annotations

import re
import time
from pathlib import Path

ITEM = re.compile(r'(?<![\w/-])([A-Za-z][\w.-]*)(?:\'s)?\s+(?:task\s+)?([A-Z]{1,4}\d+[a-z0-9]*)\b')
TTL = 20.0  # s a project's open ids are kept: the page polls
_OPEN: dict[str, tuple[float, set[str] | None]] = {}


def other_projects() -> dict[str, Path]:
    """{folder name: root} of the projects Runner Home lists, this one left out; {} when they cannot be read."""
    try:
        from agent_runner import home, state
        here = Path(state.ROOT).resolve() if getattr(state, 'ROOT', None) else None
        return {p.name: p for p in home.projects() if p.resolve() != here}
    except Exception:  # noqa: BLE001 - a nicety: with no list, nothing is left out
        return {}


def open_ids(root: Path) -> set[str] | None:
    """The ids of the open tasks in project `root`'s plan (kept TTL seconds); None when its plan cannot be read."""
    hit = _OPEN.get(str(root))
    if hit and time.monotonic() - hit[0] < TTL:
        return hit[1]
    got: set[str] | None
    try:
        from agent_runner import plan as P
        from agent_runner.config import cfg
        got = P.open_ids(P.lines(cfg(root).todo))
    except (Exception, SystemExit):  # noqa: BLE001 - unreadable: never taken as settled
        got = None
    _OPEN[str(root)] = (time.monotonic(), got)
    return got


def named_items(text: str, names) -> list[tuple[str, str]]:
    """(project, task id) for each 'PROJECT ID' (or 'PROJECT's ID', 'PROJECT task ID') in `text` whose project is
    one of `names`, matched as a whole word, any case."""
    low = {n.lower(): n for n in names}
    return [(low[m[1].lower()], m[2]) for m in ITEM.finditer(text or '') if m[1].lower() in low]


def settled(text: str, projects: dict[str, Path] | None = None, open_of=open_ids) -> bool:
    """Whether `text` names another project's items and none of them is open in its plan any more. A project whose
    plan cannot be read keeps the question."""
    projects = other_projects() if projects is None else projects
    items = named_items(text, projects) if projects else []
    if not items:
        return False
    for name, tid in items:
        ids = open_of(projects[name])
        if ids is None or tid in ids:
            return False
    return True
