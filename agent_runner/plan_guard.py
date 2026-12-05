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


def _block(ls: list[str], i: int) -> list[str]:
    """The task line at `ls[i]` and its indented note lines under it."""
    end = i + 1
    while end < len(ls) and ls[end].startswith((' ', '\t')) and ls[end].strip():
        end += 1
    return ls[i:end]


def restore_dropped(d: Path, base: str, todo_rel: str, done_rel: str) -> list[str]:
    """B999b: each task in `base`'s TODO.md (main before the merge) that is in neither TODO.md nor DONE.md in
    worktree `d` now goes back into TODO.md from `base`, whatever the merged branches did, and is logged
    (`restored ID dropped by task/X`). Returns the ids restored."""
    from agent_runner.state import git, log
    show = lambda rev: git('show', f'{rev}:{todo_rel}', cwd=d).stdout.splitlines()
    was = show(base)
    todo, done = d / todo_rel, d / done_rel
    have = P.lines(todo) if todo.exists() else []
    gone = P.lines(done) if done.exists() else []
    kept = {t for ls in (have, gone) for _, _, t, _, _ in P.iter_tasks(ls)}
    lost = [(t, i) for _, _, t, _, i in P.iter_tasks(was) if t not in kept]
    if not lost:
        return []
    merges = git('rev-list', '--merges', '--reverse', f'{base}..HEAD', cwd=d).stdout.split()
    add = []
    for tid, i in lost:
        who = 'the merge'
        for m in merges:  # the first merge whose result lacks the line its first parent had
            if any(t == tid for *_, t, _, _ in P.iter_tasks(show(f'{m}^1'))) and \
                    not any(t == tid for *_, t, _, _ in P.iter_tasks(show(m))):
                refs = git('for-each-ref', '--points-at', f'{m}^2', '--format=%(refname:short)',
                           'refs/heads/task/', cwd=d).stdout.split()
                said = git('log', '-1', '--format=%s', f'{m}^2', cwd=d).stdout.split()  # 'B12 ...' -> task/B12
                who = refs[0] if refs else f'task/{said[0].rstrip(":")}' if said else who
                break
        log(f'restored {tid} dropped by {who}', tid=tid)
        add += [l.rstrip('\n') for l in _block(was, i)]
    text = todo.read_text(encoding='utf-8') if todo.exists() else ''
    todo.write_text(text + ('' if not text or text.endswith('\n') else '\n') + '\n'.join(add) + '\n',
                    encoding='utf-8', newline='\n')
    return [t for t, _ in lost]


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
