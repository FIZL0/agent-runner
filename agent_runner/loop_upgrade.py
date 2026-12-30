"""C53: the upgrade and restart part of the end of a tick, split from loop_after; B227: the merges a due restart holds."""

from __future__ import annotations

import json
import time

from agent_runner import exit_hook, hooks, plan as P, stack
from agent_runner.sched import agent_held, ahead
from agent_runner.state import C, git, log, stopping
from agent_runner.watch import auto_upgrade, CODE, RESTART, restart_if_upgraded, watch_code


def upgrade_tick(run) -> None:
    """Upgrade, watch the code, and restart onto a new version when no merge is under way. While changed code waits
    for that moment no new merge starts (`hold_merge`), so overlapping merges cannot put it off for ever."""
    stop = stopping()
    if not stop:
        auto_upgrade(merges_hold_upgrade(run))
        watch_code(bool(run.merging or exit_hook.busy() or hooks.busy()))  # F149; B801, as below
    run.restart_due = not stop and CODE['held'] and not on_person(run)
    if run.restart_due:
        if getattr(run, 'restart_since', None) is None:
            run.restart_since = time.time()
    else:
        run.restart_since = None
    if not run.restart_due:
        start_held(run)
    elif run.held_merges and held_too_long(run):
        log(f'restart due for over {int(restart_wait_s())}s and not under way: merging the held '
            f'{", ".join(m[0] for m in run.held_merges)} now')  # B1229: a held merge never waits for ever
        start_held(run)
    from agent_runner import merge_run  # B1239: a merge waiting on a repair nobody runs does not hold the restart
    merging = merge_run.restart_holders(run.merging) if run.restart_due else run.merging
    if merging and run.restart_due and restart_stuck(run):
        if getattr(run, 'stuck_logged', None) != run.restart_since:  # B1302: once per due restart, not each tick
            run.stuck_logged = run.restart_since
            log(f'restart due for over {int(2 * restart_wait_s())}s; merges {", ".join(t.name for t in merging)} '
                f'made no end: restarting anyway, the restarted run merges their finished branches')  # B1266
        merging = []
        # B1302: CODE held means watch_code saw merges and set nothing; restart_if_upgraded only restarts on RESTART
        RESTART[0] = True
    if not merging and not stopping() and not exit_hook.busy() and not hooks.busy():  # B801: a restart forgets which slot it holds
        restart_if_upgraded()


def merges_hold_upgrade(run, now: float | None = None) -> bool:
    """B1262: merges under way hold auto_upgrade, but only up to `[run] restart_wait` since they began: a merge
    that never ends (a queue entry held for ever) must not keep out the release that fixes it."""
    now = time.time() if now is None else now
    if not run.merging:
        run.merging_since = None
        return False
    if getattr(run, 'merging_since', None) is None:
        run.merging_since = now
    return now - run.merging_since < restart_wait_s()


def on_person(run) -> bool:
    """A merge under way waits for a person (edits in the main checkout, a wrong [run] agent), for hours maybe: the
    others are not held for it."""
    from agent_runner.loop import ON_EDITS  # loop reads this module
    return bool(ON_EDITS & {t.name.removeprefix('merge:') for t in run.merging} or run.merging and agent_held())


def hold_merge(run, tid: str, n: int, sid: str) -> bool:
    """Keep finished `tid` for the restarted run, which merges task/<tid> as any finished branch. Not one with no
    commits, which nothing of it would find, and whose end takes a moment; nor a release, which a merge under way
    may wait for (`merge.hold_for_release`): each would wait for the other."""
    if not run.restart_due or P.release(tid) or main_fix(run, tid) or held_too_long(run) or not git('rev-list', '-n1', f'{stack.fork(tid, run.branch)}..task/{tid}').stdout.strip():
        return False
    from agent_runner import merge_run
    if merge_run.on() and not merge_run.restart_holds(getattr(run, 'restart_since', None), not run.merging):
        return False  # F767d: the restart waits for the merges to end, up to [run] restart_wait; nobody is held
    run.held_merges.append((tid, n, sid))
    keep_held(run.held_merges)
    log(f'{tid}: finished; its merge waits for the restart on the changed code')
    return True


def restart_wait_s() -> float:
    from agent_runner import merge_run
    return merge_run.restart_wait()


def held_too_long(run, now: float | None = None) -> bool:
    """B1229: the due restart has waited past `[run] restart_wait` (merges under way keep putting it off): held
    merges go in anyway, so a merge waiting on a held one cannot keep the restart away for ever."""
    since = getattr(run, 'restart_since', None)
    return since is not None and (time.time() if now is None else now) - since >= restart_wait_s()


def restart_stuck(run, now: float | None = None) -> bool:
    """B1266: the due restart has waited twice `[run] restart_wait`: past the first, held merges went in
    (`held_too_long`); a merge still under way after the second is stuck and no longer holds the restart."""
    since = getattr(run, 'restart_since', None)
    return since is not None and (time.time() if now is None else now) - since >= 2 * restart_wait_s()


def main_fix(run, tid: str) -> bool:
    """B1229: a critical task (a fix for main's own gate, say) never waits for a restart: other merges may wait on it."""
    from agent_runner.sched import critical_tasks
    try:
        return tid in critical_tasks(run.branch)
    except Exception:  # noqa: BLE001
        return False


def start_held(run, only=None) -> None:
    """Start the held merges (those of the tasks in `only`): no restart is due any more."""
    go = [m for m in run.held_merges if only is None or m[0] in only]
    run.held_merges = [m for m in run.held_merges if m not in go]
    keep_held(run.held_merges)
    due, run.restart_due = run.restart_due, False
    for m in go:
        run.merge_in(*m)
    run.restart_due = due


def start_asked(run) -> None:
    """A held task that a drop, change or restyle asks about: its merge thread answers that (`_finish`), as ever."""
    from agent_runner.loop_requests import halt_requests  # it reads loop, which reads this module
    if run.held_merges:
        start_held(run, {*halt_requests(), *P.requests(C, 'restyle')})


HELD_FILE = 'held-merges.json'  # B905: the merges a due restart holds, for the restarted run


def keep_held(held) -> None:
    """B905: note the held merges where the restarted process finds them (`take_held`); none: no note."""
    f = C.notes(HELD_FILE)
    try:
        if held:
            f.write_text(json.dumps([list(m) for m in held]), encoding='utf-8')
        else:
            f.unlink(missing_ok=True)
    except OSError:
        pass


def take_held(branch: str) -> list[tuple[str, int, str]]:
    """B905: the merges the run before the restart held, whose task/<ID> still has commits `branch` lacks. Each is
    merged by the restarted run whatever its plan line says (a finished task's `done` may have ticked it), so its
    files are freed. The note is read once."""
    f = C.notes(HELD_FILE)
    try:
        got = json.loads(f.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    f.unlink(missing_ok=True)
    left = set(ahead(branch))
    out = []
    for m in got if isinstance(got, list) else []:
        if isinstance(m, list) and len(m) == 3 and m[0] in left and m[0] not in {o[0] for o in out}:
            out.append((str(m[0]), int(m[1] or 0), str(m[2] or '(unknown)')))
    return out
