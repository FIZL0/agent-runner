"""B952: a slot starts a task only when its plan line is there. A task ticked (or moved to DONE.md) in the main
checkout's plan is never started; a task whose line is missing from the slot worktree's plan gets the run's
branch merged in first (a task added right before the slot started), and when it is still missing the slot is
not started, so the next pick retries it on a fresh base instead of the agent asking the person."""

from __future__ import annotations

from pathlib import Path

from agent_runner import plan as P


def box_of(path: Path, tid: str) -> str | None:
    """The character in `tid`'s [ ] in the plan file `path`; None when the file or the line is not there."""
    try:
        ls = P.lines(path)
    except OSError:
        return None
    return next((box for _, box, t, _, _ in P.iter_tasks(ls) if t == tid), None)


def ticked(tid: str, todo: Path, done: Path) -> bool:
    """True when the main checkout's plan says `tid` is finished: ticked in TODO.md, or gone from it to DONE.md."""
    box = box_of(todo, tid)
    if box is not None:
        return box == 'x'
    return box_of(done, tid) is not None


def ensure_line(tid: str, wt_todo: Path, merge, main_todo: Path | None = None) -> bool:
    """True when the worktree's plan `wt_todo` has `tid`'s line, after `merge()` (bring in the run's branch) when
    it had not, and else after copying the line from the main checkout's plan `main_todo` (added there but not
    committed yet). `merge` returns True when it merged cleanly."""
    if box_of(wt_todo, tid) is not None:
        return True
    if merge() and box_of(wt_todo, tid) is not None:
        return True
    if main_todo is None or wt_todo.resolve() == main_todo.resolve():
        return False
    try:
        ls = P.lines(main_todo)
        line = next((ls[i] for _, _, t, _, i in P.iter_tasks(ls) if t == tid), None)
        if line is None:
            return False
        text = wt_todo.read_text(encoding='utf-8')
        wt_todo.write_text(text + ('' if not text or text.endswith('\n') else '\n') + line.rstrip('\n') + '\n',
                           encoding='utf-8')
    except OSError:
        return False
    return box_of(wt_todo, tid) is not None
