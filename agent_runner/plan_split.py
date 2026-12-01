"""C73: a task too big for one session (F177, B196), taken out of plan.py.

Moved out of plan.py with no change: plan.py imports every name here at its end, so `plan.<name>` and the
names inside plan.py work as before. Import `agent_runner.plan` first."""
from __future__ import annotations

import calendar
import math
import re
import time

from agent_runner.plan import (FIELD, ITEM, PROG, SKIPPED, SPLIT, _find, _item_block, _write, ensure, fields,
                               files_on_line, iter_tasks, lines, prose, release, waits_on)

OUTCOME = re.compile(r'\((\d{1,2})\)|(?<!\S)(\d{1,2})[.)](?=\s)')  # (1), 1. or 1)
SIZE_CHARS = 400  # characters of text that weigh as much as one code file; a numbered outcome weighs as two


def outcomes(text: str) -> int:
    """How many numbered outcomes `text` lists: (1) (2) (3), 1. 2. or 1) 2), each list counted from its 1; a lone
    number is no list."""
    n = run = 0
    for a, b in OUTCOME.findall(text):
        k = int(a or b)
        if k == run + 1:
            run = k
        elif k == 1:
            n, run = n + (run if run > 1 else 0), 1
    return n + (run if run > 1 else 0)


def size(blk: list[str], docs: list[str] = ()) -> tuple[int, int, int, int]:
    """(size, code files, numbered outcomes, characters of text) of a task's lines: each file on it that `docs`
    (`[run] docs_files`) does not match is 1, a numbered outcome 2, SIZE_CHARS of text 1. Its long form is not
    read: reference text there makes no task bigger."""
    from agent_runner.done import docs_only
    files = [f for f in files_on_line('\n'.join(blk)) if not docs_only([f], docs)]
    text = '\n'.join([prose(blk[0]), *blk[1:]]) if blk else ''
    n = outcomes(text)
    return len(files) + 2 * n + len(text) // SIZE_CHARS, len(files), n, len(text)


def too_big(tid: str, c, todo) -> str:
    """Why open task `tid` is over `[run] task_size` (0 is off): 'size 37, over 10: 19 code files, …'; else ''.
    Never a concept or a release (they build nothing), nor a task already `(split into …)` parts."""
    ls = lines(todo)
    i = next((i for i, l in enumerate(ls) if (m := ITEM.match(l)) and m.group(3).rstrip('.') == tid), None)
    return '' if i is None else _big(_item_block(ls, i), tid, c)


def _big(blk: list[str], tid: str, c) -> str:
    """`too_big` of a task's lines `blk`."""
    from agent_runner.plan_concepts import concept  # C52: the module imports this one
    try:
        most = int(c.run.get('task_size') or 0)
    except (TypeError, ValueError):
        return ''
    if most <= 0 or concept(tid) or release(tid):
        return ''
    if ITEM.match(blk[0]).group(2) == 'x' or SPLIT.search(blk[0]):
        return ''
    n, files, parts, chars = size(blk, c.run.get('docs_files') or [])
    if n <= most:
        return ''
    return (f'size {n}, over [run] task_size {most}: {files} code file{"s" * (files != 1)}, {parts} numbered '
            f'outcomes, {chars:,} characters of text')


# B196: `plan add` of a task too big for one session writes `| split-by: <when>` on its line, and no run starts it
# before then, so its author can split it. On the line, so every machine's run and a branch's merge carry it.
SPLIT_BY = 'split-by'
SPLIT_HOLD = 300  # seconds, fixed: a session that never splits its task only delays it


def split_stamp(now: float | None = None) -> str:
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime((time.time() if now is None else now) + SPLIT_HOLD))


def split_left(line: str, now: float | None = None) -> float:
    """Seconds a task's line still holds it for its author to split it (B196); 0 for none, or a time that does not
    read or lies over two SPLIT_HOLDs ahead (another machine's wrong clock)."""
    try:
        by = calendar.timegm(time.strptime(fields(line).get(SPLIT_BY, [''])[0], '%Y-%m-%dT%H:%M:%SZ'))
    except (ValueError, IndexError):
        return 0
    left = by - (time.time() if now is None else now)
    return left if 0 < left <= 2 * SPLIT_HOLD else 0


def split_in(left: float) -> str:
    """When a held task starts, for `left` seconds: 'starts in 4 min if it is not'."""
    return f'starts in {math.ceil(left / 60)} min if it is not'


def split_waits(ls: list[str], now: float | None = None, busy=()) -> dict[str, str]:
    """B196: {task: 'waits to be split, starts in 4 min if it is not'} for the open tasks held for their author,
    but for the `busy` ones (running, or taken by hand) and those that wait for another task."""
    live = {tid for _, box, tid, _, _ in iter_tasks(ls) if box != 'x'}
    return {tid: f'waits to be split, {split_in(left)}' for section, box, tid, _, i in iter_tasks(ls)
            if box == ' ' and tid not in busy and not section.startswith(SKIPPED) and (left := split_left(ls[i], now))
            and not live & (set(waits_on(ls, i)) - {tid})}


def _unheld(line: str) -> str:
    """A task line without its split-by field."""
    return FIELD.sub(lambda m: '' if m.group(1) == SPLIT_BY else m.group(0), line)


def end_split_hold(tid: str, todo=None) -> None:
    """The task is split, or small enough now: a run may start it at once."""
    todo, _ = ensure(todo)
    ls = list(lines(todo))
    i = _find(ls, tid)
    if (now := _unheld(ls[i])) != ls[i]:
        ls[i] = now
        _write(todo, ls)


def big_note(tid: str, x) -> str:
    """What `plan add`, `edit`, `note` and an approval add to their message about a task over the size."""
    why = too_big(tid, x.c, x.todo)
    return why and (f'\n{tid} is too big for one session ({why}). Split it now: `{PROG} add {tid} "<part>" --files …` '
                    f'for each part ({tid}a, {tid}b, …; `--after` a part it needs, never {tid}), then `{PROG} edit '
                    f'{tid} "<title> (split into {tid}a, {tid}b)"`; {tid} ticks itself once its parts land')


