"""F839: Needs you sheds stale items before the Needs-you review (`need_review_sweep.sweep`) looks at a project.

- A "couldn't reproduce …; which build / how did you …?" question left unanswered for `NO_REPRO_DAYS` days is
  dropped as not reproduced; a reply that comes later restores the task with the reply noted (`reopen_on_reply`,
  from `plan._answer`).
- Of the asks to update agent-runner to a version, only the newest stays: older ones are dropped as overtaken by
  it, and every one whose version is installed now is reopened for its agent.
Plan edits go through `cmd` (the project's own `run plan`), as in the sweep."""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Callable

NO_REPRO_DAYS = 7
NO_REPRO = re.compile(r"\b(?:couldn'?t|could not|can'?t|cannot|did not|didn'?t|unable to) reproduce\b", re.I)
NO_REPRO_ASK = re.compile(r'\bwhich (?:build|version)\b|\bhow (?:exactly )?(?:did you|were|was)\b|'
                          r'\bwhat (?:build|steps)\b|\bolder \S+ build\b', re.I)  # T199: live wordings too
CLOSED_WHY = f'not reproduced: no answer in {NO_REPRO_DAYS} days'
UPGRADE = re.compile(r'\b(?:update|upgrade) (?:the installed )?agent-runner to v?(\d+(?:\.\d+)+)', re.I)


def _v(s: str) -> tuple[int, ...]:
    return tuple(int(x) for x in s.split('.'))


def no_repro_question(what: str) -> bool:
    """A question that says the bug was not reproduced and asks the person for the build or the steps."""
    return bool(NO_REPRO.search(what) and NO_REPRO_ASK.search(what))


def actions(asks: list[tuple], asked: dict[str, str], have: str | None, now: dt.datetime) -> list[tuple[str, str, str]]:
    """What to do with project's waiting `asks` (`plan.asks`'s shape): (verb, task id, why) with verb 'drop' or
    'unblock'. `asked` maps task id to its 'YYYY-MM-DD HH:MM' stamp; `have` the installed agent-runner version."""
    out, ups = [], []
    for label, tid, _k, what, _link, _title, _shelved in asks:
        if m := UPGRADE.search(what):
            ups.append((_v(m.group(1)), m.group(1), tid))
            continue
        if no_repro_question(what) and (at := asked.get(tid)):
            try:
                age = now - dt.datetime.strptime(at, '%Y-%m-%d %H:%M')
            except ValueError:
                continue
            if age >= dt.timedelta(days=NO_REPRO_DAYS):
                out.append(('drop', tid, CLOSED_WHY))
    if ups:
        newest = max(ups)
        for v, s, tid in ups:
            if v < newest[0]:
                out.append(('drop', tid, f'overtaken by {newest[2]}: its ask for agent-runner {newest[1]} replaces '
                                         f'this one for {s}'))
            elif have and _v(have) >= v:
                out.append(('unblock', tid, f'agent-runner {have} is installed now (asked for {s}): go on'))
    return out


def settle(root: Path, cmd: Callable[..., tuple[bool, str]], have: str | None = None,
           now: dt.datetime | None = None) -> list[str]:
    """Apply `actions` to project `root`; the run.log lines of what changed."""
    from . import plan as P
    from .config import Config
    c = Config(root)
    if have is None:
        from .watch_upgrade import installed_version
        have = installed_version()
    try:
        acts = actions(P.asks(c.todo), P.asked_at(c.todo), have, now or dt.datetime.now())
    except (OSError, SystemExit):
        return []
    lines = []
    for verb, tid, why in acts:
        ok, said = cmd(root, verb, tid, why)
        lines.append(f'Needs you: {"dropped" if verb == "drop" else "reopened"} {tid}: {why}' if ok else
                     f'Needs you: could not {verb} {tid}: {said[:200]}')
    return lines


def closed_unanswered(tid: str, done: str | Path) -> bool:
    """`tid` was dropped by `settle` for want of an answer (its DONE.md line says so)."""
    try:
        text = Path(done).read_text(encoding='utf-8')
    except OSError:
        return False
    pat = rf'\*\*{re.escape(tid)}\*\*(?:(?!\n\s*- \[).)*?dropped: {re.escape(CLOSED_WHY)}'
    return bool(re.search(pat, text, re.S))


def reopen_on_reply(tid: str, todo, done) -> bool:
    """A reply to a question `settle` closed: the task comes back open (its note added by the caller)."""
    if not closed_unanswered(tid, done):
        return False
    from .plan_drop import restore
    return bool(restore(tid, todo=todo, done=done))
