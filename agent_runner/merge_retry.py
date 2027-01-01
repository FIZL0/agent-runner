"""F813: a merge whose gate fails is repaired until it passes, not parked after one repair session.

`repair` calls `merge.repair_merge` again when a session ends without a usable fix (it committed nothing,
rewrote the merge, or left edits uncommitted): the worktree goes back to the merge as it was, and the next
session reads what the last one got wrong beside the gate's output. A repair that commits a fix goes back to
the queue, where the gate runs again (and a new failure gets a new repair). Only a why that no new session
can change (repairs off, no agent can run) ends the repair, and REPAIR_TRIES bounds the sessions per failure
so a session that never manages it cannot run for ever."""
from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Callable

REPAIR_TRIES = 4  # repair sessions on one gate failure before it gives up
RETRY = ('the repair session committed nothing', 'the repair session rewrote the merge',
         'the repair session left edits uncommitted')
RERUN_WHY = 'the repair session found a flaky test, no clash: '  # == merge.FLAKE: the gate runs once more
RERUN: set = set()  # B1204: tasks whose silent no-commit repair already had its one gate rerun
KILLED = re.compile(r'signal 9\b|\bsigkill\b|killed by signal|exit (?:code|status) 137\b|\breturned -9\b|'
                    r'running low on memory|out of memory|\boom[- ]kill|'
                    r'line \d+: +\d+ Killed\b', re.I)  # T273: bash's line for a child the kernel (OOM) killed
MEMORY_WAIT = 1800  # B1304b: the most seconds a killed gate waits for memory before it runs again


def killed(out: str) -> bool:
    """B1304b: the gate's output shows a process ended by the memory guard or by signal 9: no code fault."""
    return bool(KILLED.search(out or ''))


def wait_memory(ok: Callable[[], bool] | None = None, limit: float = MEMORY_WAIT, step: float = 15) -> None:
    """Wait (at most `limit` seconds) until the run's memory check passes."""
    if ok is None:
        from .gate_pool import memory_ok as ok
    end = time.monotonic() + limit
    while not ok() and time.monotonic() < end:
        time.sleep(step)


KILLED_TRIES = 3  # B1358: gate runs of one batch while each is killed, before the last one's why counts


def gate_unkilled(run: Callable[[], str | None], out: Path, say: Callable[[str], None], tid: str,
                  tries: int = KILLED_TRIES) -> str | None:
    """B1358: run the gate (`run`) once memory is free; a run whose output (`out`) shows it was killed for
    memory runs again on the same batch, so no member is blamed or sent out for a kill."""
    for i in range(tries):
        wait_memory()
        why = run()
        if not why or i == tries - 1 or not killed(out.read_text(encoding='utf-8', errors='replace')
                                                   if out.exists() else ''):
            return why
        say(f'{tid}: the gate was killed (low memory); the same batch runs again once memory is free')
    return why


def held_by_edits(why: str | None) -> bool:
    """B1371: the merge's why is join.EDITED (the main checkout's uncommitted edits hold it)."""
    from .join import EDITED
    return (why or '').lstrip().startswith(EDITED)


def wait_edits(limit: float | None = None, step: float | None = None) -> None:
    """B1371: wait (at most LAND_WAIT s) until the main checkout has no uncommitted edits, as land() does."""
    from .join import EDITS_POLL, LAND_WAIT
    from .state import edited
    end = time.monotonic() + (LAND_WAIT if limit is None else limit)
    while edited() and time.monotonic() < end:
        time.sleep(EDITS_POLL if step is None else step)


def retryable(why: str | None) -> bool:
    """A repair's why that another session may fix: it did not commit a usable fix on top."""
    return bool(why) and why.startswith(RETRY)


def on_top(start: str, d: Path, git: Callable) -> bool:
    """B1196: a session that rewrote the merge (amended it, or reset and merged again) with a clean tree that
    differs from the merge's: that tree becomes one commit on top of the merge `start`, checked out in `d`."""
    if git('status', '--porcelain', '--untracked-files=no', cwd=d).stdout.strip():
        return False
    tree = git('rev-parse', 'HEAD^{tree}', cwd=d).stdout.strip()
    if not tree or tree == git('rev-parse', f'{start}^{{tree}}', cwd=d).stdout.strip():
        return False
    msg = git('log', '-1', '--format=%B', 'HEAD', cwd=d).stdout.strip() or 'repair the merge'
    new = git('commit-tree', tree, '-p', start, '-m', msg + '\n\n(B1196: the repair session rewrote the merge; '
              'its tree is kept as a commit on top)', cwd=d).stdout.strip()
    if not new:
        return False
    git('checkout', '-q', '-f', '--detach', new, cwd=d)
    return True


def repair(tid: str, branch: str, d: Path, gate_log: Path, *, repair_merge: Callable, git: Callable,
           log: Callable = lambda s: None, tries: int = REPAIR_TRIES,
           final: Callable = lambda why: False, hold: Callable = lambda: None, rerun: bool = False,
           memory: Callable = wait_memory, edits: Callable | None = None) -> str | None:
    """`repair_merge(tid, branch, d)` until it commits a fix on top (None) or says why no session can (that
    why); a retryable why resets `d` to the merge and tries again, with the last why added to `gate_log`.
    A gate whose process was killed (signal 9, the memory guard) gets no session: once memory is back it is
    RERUN_WHY, which the caller takes as one more gate run, with no strike on the task."""
    try:
        out = gate_log.read_text(encoding='utf-8')
    except OSError:
        out = ''
    if killed(out):
        log(f'{tid}: the gate had a process killed (signal 9 or low memory), no fault of the code; '
            'the gate runs again once memory is back, with no repair session')
        memory()
        return RERUN_WHY
    if held_by_edits(out):  # B1371: no session can commit the person's edits: wait for them as land_edited does
        log(f'{tid}: the merge is held by uncommitted edits in the main checkout, no fault of the code; '
            'no repair session: the merge runs again once they are committed')
        (edits or wait_edits)()
        return RERUN_WHY
    start = git('rev-parse', 'HEAD', cwd=d).stdout.strip()
    why = prev = None
    for n in range(1, tries + 1):
        hold()  # B1175: no repair session starts while the usage limits pause the run
        why = repair_merge(tid, branch, d)
        if why and why.startswith(RETRY[1]) and on_top(start, d, git):
            log(f'{tid}: repair {n} rewrote the merge; its fix is kept as a commit on top of the merge')
            return None
        if not retryable(why) or final(why):  # an answer (MAIN: ...) is not a failed session
            return why
        if rerun and n == 1 and why.startswith(RETRY[0]) and tid not in RERUN:
            # B1204: committed nothing and no FLAKE:/MAIN: last line (prose): most often a flake; one gate rerun
            RERUN.add(tid)
            log(f'{tid}: the repair session committed nothing and gave no FLAKE:/MAIN: line; the gate runs once more')
            return RERUN_WHY
        kind = next((r for r in RETRY if why.startswith(r)), why)
        if kind == prev:  # C109/B1265: the same kind of reason twice (its details may differ): a 3rd says the same
            log(f'{tid}: repair {n} gave the same reason as the one before; parked with it')
            return why
        prev = kind
        log(f'{tid}: repair {n} of {tries} did not fix it ({why[:160]}); another repair session starts on the merge')
        git('checkout', '-q', '-f', '--detach', start, cwd=d)  # the repair worktree only: back to the merge
        gate_log.write_text(out + f'\n\nThe last repair session did not fix it: {why}\n'
                            'Commit a fix on top of the merge (never rewrite it) that makes the failing tests pass; '
                            'when a test itself is wrong (flaky, racing), fix the test.\n', encoding='utf-8')
    return why


def bisect(group: list[str], fails: Callable[[list[str]], bool | None], *, failing: bool = True,
           slots: Callable[[], int] = lambda: 1) -> list[str]:
    """F902: every task of a red batch `group` that fails by itself, found by testing BOTH halves of a red group
    (at once when `slots()` gives 2 or more free gate slots) and splitting again each half that fails. So k
    culprits in a batch cost about 2 gate rounds of wall time, not k+1 serial gates. `fails(g)` says whether
    `g` alone is red (None: it cannot be built, so each task is tried alone). A red group whose halves both pass
    is a clash between them: none of it is blamed ([]). `failing`: the group is already known red."""
    if not group:
        return []
    if len(group) == 1:
        return list(group) if failing or fails(group) else []
    half, rest = group[:len(group) // 2], group[len(group) // 2:]
    if slots() >= 2:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as ex:
            a, b = list(ex.map(fails, (half, rest)))
    else:
        a, b = fails(half), fails(rest)
    out: list[str] = []
    for part, f in ((half, a), (rest, b)):
        if f is None:
            out += [t for t in part if fails([t])]
        elif f:
            out += bisect(part, fails, failing=True, slots=slots)
    return out
