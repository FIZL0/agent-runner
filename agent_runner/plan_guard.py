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
    if main_todo is not None and box_of(main_todo, tid) is None:
        return True  # not in the main checkout's plan either: a fresh base would not bring it, nothing to wait for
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
                           encoding='utf-8', newline='\n')
    except OSError:
        return False
    return box_of(wt_todo, tid) is not None


def ticked_start(n: int, tid: str) -> bool:
    """`slots.start`'s check: True (and logged) when `tid` is finished in the main checkout's plan."""
    from agent_runner.state import C, log
    if ticked(tid, C.todo, C.plan_dir / 'DONE.md'):
        log(f'slot {n}: {tid} is ticked in the plan: not started')
        return True
    return False


def line_in_slot(n: int, tid: str, d: Path, branch: str) -> bool:
    """`slots.start`'s check that slot worktree `d` has `tid`'s plan line (merging `branch`, else copying it);
    False (and logged) when it still has not, so the slot is not started and the next pick retries."""
    import os
    from agent_runner.state import C, git, log
    wt_todo = C.todo if C.plan_external else d / os.path.relpath(C.todo, C.root)

    def merge() -> bool:
        if git('merge', '-q', '--no-edit', branch, cwd=d).returncode == 0:
            return True
        git('merge', '--abort', cwd=d)
        return False
    if ensure_line(tid, wt_todo, merge, C.todo):
        return True
    log(f'slot {n}: {tid}\'s line is not in its worktree\'s plan, even after merging {branch}: not started')
    return False
