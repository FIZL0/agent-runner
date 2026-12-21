"""App user, the cost of a pass (F824c): an `(app use)` task's session stops at the project's `[app_user] tokens`, and
never past the run's own caps ([run] task_tokens, task_usd); it is one agent (no subagents); past its cap it is told
to stop the way an audit is (land its report, not park it), and its report's `Tokens: <spent> of <cap>` line is what
the person reads in History."""
from __future__ import annotations

import re
from pathlib import Path

from agent_runner import app_user

LINE = re.compile(r'Tokens:\s*~?([\d,_.]+)\s*([kKmM]?)\s+of\s+~?([\d,_.]+)\s*([kKmM]?)')

# what the pass's brief adds about its cost
CAP = ('One agent: start no subagents. It stops at {cap:,} tokens ([app_user] tokens; input, cache writes and output): '
       'before that, finish with what you have. The report ends with the line `Tokens: <spent> of {cap:,}`, and `done` '
       'gets the same line in `--did`, so it shows in History.\n')

# what a pass past its cap is told, in place of brief.BUDGET_STOP: what it found lands
STOP = ('Stop now: {tid} has used its cap ({why}). Use the app no more: run its stop command. If your `{runner} done` is '
        'already running, let it finish and do nothing else. Otherwise write what you have in the report, name what you '
        'did not try under `## Not tried`, end it with the line `Tokens: <spent> of <cap>` from the numbers above, then '
        'run `{runner} done {tid} "<message>" --did "<what you tried>. Tokens: <spent> of <cap>"` and `{runner} finish`.')


def settings(file: Path | None = None) -> dict | None:
    """The project's `[app_user]` settings (from `file`, else the run's config file), or None."""
    if file is None:
        from agent_runner import state as S
        file = getattr(S.C, 'file', None)
    return app_user.read(file) if file else None


def is_pass(tid: str, ls: list[str] | None = None) -> bool:
    """Is `tid` an `(app use)` task, by the plan's lines `ls` (else the plan file's)."""
    from agent_runner import plan as P, state as S
    try:
        ls = P.lines(S.C.todo) if ls is None else ls
    except (OSError, AttributeError):
        return False
    return any(t == tid and app_user.tagged(ls[i]) for _, _, t, _, i in P.iter_tasks(ls))


def caps(own: tuple, cap: int) -> tuple:
    """The caps (tokens, dollars) of a pass whose own caps are `own` and whose `[app_user] tokens` is `cap`: the lower
    token cap, never more than the run allows."""
    toks = [c for c in (cap, own[0]) if c]
    return (min(toks) if toks else 0), own[1]


def budget(tid: str, own: tuple, tokens: int, usd: float, cfg: dict | None = None,
           ls: list[str] | None = None) -> tuple[tuple, str, str, str]:
    """As `audit.budget`: (its caps, why `tid`'s spend is past them or '', what it is told, what the run log says).
    An `(app use)` task with an `[app_user]` block stops at its token cap; any other task is the audit's to judge."""
    from agent_runner import audit
    from agent_runner.cost import over_budget
    if not is_pass(tid, ls) or (cfg := cfg if cfg is not None else settings()) is None:
        return audit.budget(tid, own, tokens, usd)
    mine = caps(own, cfg['tokens'])
    why = over_budget(tokens, usd, *mine)
    if why and mine[0] != own[0]:
        why = why.replace('[run] task_tokens', '[app_user] tokens')
    return mine, why, STOP, 'told it to stop the app and land what it found'


def cap_text(cfg: dict | None) -> str:
    """The brief's paragraph on a pass's cost, '' with no `[app_user]` block."""
    return CAP.format(cap=int(cfg['tokens'])) if cfg else ''


def _n(num: str, unit: str) -> int:
    v = float(num.replace(',', '').replace('_', ''))
    return int(v * {'k': 1_000, 'm': 1_000_000}.get(unit.lower(), 1))


def spent(text: str) -> tuple[int, int] | None:
    """(spent, cap) from the last `Tokens: <spent> of <cap>` line of a report or summary `text`, or None."""
    found = LINE.findall(text or '')
    if not found:
        return None
    a, au, b, bu = found[-1]
    try:
        return _n(a, au), _n(b, bu)
    except ValueError:
        return None


def history_line(text: str) -> str:
    """The line History shows of a pass's cost: `Tokens: 312,000 of 400,000`, with `(past its cap)` when it was."""
    got = spent(text)
    if not got:
        return ''
    s, c = got
    return f'Tokens: {s:,} of {c:,}' + (' (past its cap)' if c and s > c else '')
