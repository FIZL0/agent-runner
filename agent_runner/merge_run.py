"""F767d: the merge queue in the run: finished tasks enter `merge_queue`, their gates run in `gate_pool` on the
tests `test_map` picks, and they land on the shared branch in queue order.

Each entry is built in a gate worktree as the shared branch plus every entry ahead of it, then itself (a
speculative stack). A conflict or a failing gate takes the entry out of the queue to a repair (a fix session in
the run); once repaired it comes back at the back. Nothing else holds a merge: a red main's fix is critical, so it
is just first in the queue, and a release is one more entry.

`[run] merge_queue = false` keeps the old merge path (merge.merge_tries) for one release.
"""
from __future__ import annotations

import subprocess
import threading
import time
from pathlib import Path
from typing import Callable

from agent_runner import gate_pool as GP, merge_queue as MQ, test_map

RESTART_WAIT = 30 * 60  # s: default for [run] restart_wait


def on() -> bool:
    """The merge queue runs the merges ([run] merge_queue, on by default)."""
    try:
        from agent_runner.state import C
        v = C.run.get('merge_queue', True)
    except Exception:  # noqa: BLE001 - no config loaded (a test, a bare import)
        return True
    return v is not False and str(v).lower() not in ('false', '0', 'no', 'off')


def release_entry(tid: str) -> bool:
    """F767e: is queue entry `tid` a release (kind V)?"""
    from agent_runner import plan as P
    return P.release(tid)


def restart_wait() -> float:
    try:
        from agent_runner.state import C
        return float(C.run.get('restart_wait', RESTART_WAIT))
    except Exception:  # noqa: BLE001
        return RESTART_WAIT


def restart_holds(due_since: float | None, queue_empty: bool, now: float | None = None) -> bool:
    """Whether a due restart may stop new merges: never while it waits for the queue to empty, only once it has
    waited `[run] restart_wait`; an empty queue restarts at once and holds nothing."""
    if due_since is None or queue_empty:
        return False
    return (time.time() if now is None else now) - due_since >= restart_wait()


def _git(d, *a) -> subprocess.CompletedProcess:
    return subprocess.run(['git', *a], cwd=str(d), capture_output=True, text=True)


def join_merge(d: Path, ref: str, msg: str, tid: str, no_ff: bool = False) -> bool:
    """B1135: `ref` merged into `d` as the old path builds a merge: its doubled task ids renumbered first
    (`join.renumber_doubles`), then the record-per-line files (CHANGELOG.md, plan/TODO.md, DONE.md) joined
    (`join.joined`); False, with the merge aborted, only on a conflict the join cannot do."""
    from agent_runner import join as J
    try:
        ref = J.renumber_doubles(ref, 'HEAD', tid, d)
    except Exception:  # noqa: BLE001 - a renumber is a nicety (no plan, no settings): merge the branch as it is
        pass
    if no_ff:
        r = _git(d, 'merge', '-q', '--no-ff', '--no-edit', '-m', msg, ref)
        files = [] if not r.returncode else _git(d, 'diff', '--name-only', '--diff-filter=U').stdout.split() or None
    else:
        files = J.merge_into(d, ref, msg, tid)
    try:
        ok = files is not None and (not files or J.joined(files, tid, d))
    except Exception:  # noqa: BLE001 - a join that crashes is a conflict, for a fix session
        ok = False
    if not ok:
        _git(d, 'merge', '--abort')
    return ok


def tidy_plan(d: Path, branch: str, tids: tuple) -> None:
    """B1135: as the old path's merge built ahead: notes carried onto ticked tasks and ticked tasks archived, committed."""
    try:
        from agent_runner import merge as M, plan as P
        from agent_runner.state import C, plan_rel
        if C.plan_external:
            return
        M.carry_notes(_git(d, 'rev-parse', branch).stdout.strip(), d)
        P.archive(d / plan_rel('TODO.md'), d / plan_rel('DONE.md'))
        files = [plan_rel('TODO.md'), plan_rel('DONE.md')]
        if _git(d, 'status', '--porcelain', '--', *files).stdout.strip():
            _git(d, 'commit', '-qm', f'{tids[0]}: archive ticked tasks', '--', *files)
    except Exception as e:  # noqa: BLE001 - no settings loaded (a bare QueueRun in a test): the merge as it is
        try:
            from agent_runner.state import log
            log(f'{tids[0]}: the queued stack kept its plan as merged (no notes carried, no archive): {e!r}')
        except Exception:  # noqa: BLE001
            pass


class QueueRun:
    """Drives one shared branch's merge queue. `repair(tid, why)` returns True when task/<tid> was repaired (it
    requeues), `land(tid)` lands it (default: merge task/<tid> into the checked-out branch of `repo`),
    `urgent(tid)` says a red main's fix or a critical task. `gate_cmd(tid, dir, suites, full)` is the gate."""

    def __init__(self, repo: Path, branch: str, gate_cmd: Callable[[str, Path, list, bool], str], *,
                 size: int | None = None, root: Path | None = None,
                 repair: Callable[[str, str], bool] | None = None,
                 land: Callable[[str], str | None] | None = None,
                 urgent: Callable[[str], bool] = lambda t: False, can_start=None, log=print,
                 ref: Callable[[str], str] | None = None):
        self.repo, self.branch, self.log = Path(repo), branch, log
        self.queue = MQ.MergeQueue()
        self.since_full = 0  # merges tested since the last whole gate (F769)
        self.repair, self.urgent = repair, urgent
        self._land = land or self._merge_in
        self._gate_cmd = gate_cmd
        self.stacks: dict[str, tuple] = {}     # entry -> the stack its running gate builds
        self.waiting: list[tuple[str, tuple]] = []  # to start once a gate is free
        self.why: dict[str, str] = {}
        self.conflicted: dict[str, tuple] = {}  # B1135: entry -> the stack it conflicted with (a fix, not a repair)
        self.out: dict[str, str] = {}  # entry -> its failed gate's whole output, for the repair
        self.landed: list[str] = []
        self.results: dict[str, str | None] = {}  # entry -> None (landed) or why it is out for good
        self.lock = threading.RLock()
        self.ref = ref or (lambda t: f'task/{t}')
        kw = {'can_start': can_start} if can_start else {}
        self.pool = GP.GatePool(root or self.repo.parent / 'gates', self._cmd, size=size, repo=self.repo,
                                prepare=self._prepare, **kw)

    # --- in --------------------------------------------------------------------
    def add(self, tid: str) -> None:
        with self.lock:
            self.results.pop(tid, None)
            self.queue.add(tid, urgent=self.urgent(tid))
        self.log(f'{tid}: finished; in the merge queue ({self.queue.order().index(tid) + 1} of {len(self.queue.order())})')

    def empty(self) -> bool:
        return not self.queue.entries

    # --- gates -----------------------------------------------------------------
    def _prepare(self, tid: str, d: Path) -> None:
        base = self.stacks[tid]
        _git(d, 'merge', '--abort')
        if _git(d, 'checkout', '-q', '-f', '--detach', self.branch).returncode:
            raise RuntimeError(f'cannot check out {self.branch}')
        for t in (*base, tid):
            if not join_merge(d, self.ref(t), f'{t}: queued merge', t):
                with self.lock:
                    self.conflicted[tid] = tuple(base[:base.index(t)] if t in base else base)
                raise RuntimeError(f'task/{t} conflicts with the stack, past what the join of record files can do')
        tidy_plan(d, self.branch, (*base, tid))

    def _cmd(self, tid: str, d: Path) -> str:
        changed = _git(self.repo, 'diff', '--name-only', f'{self.branch}...{self.ref(tid)}').stdout.split()
        suites, full = test_map.pick(d, changed)
        if release_entry(tid):  # F767e: a release always runs the full gate
            suites, full = test_map.suites(d), True
        else:
            from agent_runner.state import C
            try:
                every = int(C.run['full_gate_every'])
            except Exception:  # noqa: BLE001 - no settings loaded: the default
                every = test_map.FULL_GATE_EVERY
            if not full and test_map.full_gate_due(self.since_full, every):
                suites, full = test_map.suites(d), True
        self.since_full = 0 if full else self.since_full + 1
        return self._gate_cmd(tid, d, suites, full)

    def _start(self) -> None:
        self.waiting += [t for t, _ in self.queue.to_test()]
        keep = []
        for tid in self.waiting:
            e = next((e for e in self.queue.entries if e.task == tid), None)
            if not e or e.state != MQ.TESTING:
                continue  # dropped or restacked meanwhile (to_test gives it again)
            if tid in self.pool.running():
                self.pool.cancel(tid)  # its old stack's gate: stale now
                keep.append(tid)
                continue
            self.stacks[tid] = e.base
            if self.pool.start(tid) is None:
                keep.append(tid)
        self.waiting = list(dict.fromkeys(keep))

    def _collect(self) -> None:
        for r in self.pool.collect():
            if r.status == 'cancelled':
                continue
            base = self.stacks.get(r.entry)
            if base is None:
                continue
            if r.status == 'pass':
                self.queue.passed(r.entry, base)
                continue
            if not self.queue.failed(r.entry, base):
                continue  # a stale gate's result
            self.out[r.entry] = r.output
            last = r.output.strip().splitlines()[-1:]
            self.why[r.entry] = 'its gate failed' + (f': {last[0].strip()[:200]}' if last else '')
            self.log(f'{r.entry}: its gate failed; out of the queue for a repair, the others go on')
            for e in self.queue.entries:  # restacked behind it: their old gates are worthless
                if e.state == MQ.PENDING and e.task in self.pool.running():
                    self.pool.cancel(e.task)
            self._repair(r.entry)

    def _merge_in(self, tid: str) -> str | None:
        if not join_merge(self.repo, self.ref(tid), f'{tid}: merged by the queue', tid, no_ff=True):
            return 'conflict'
        return None

    def _do_land(self) -> None:
        for tid in self.queue.land():
            for t, b in list(self.stacks.items()):  # main now holds it: as the queue drops it from bases
                if b and b[0] == tid:
                    self.stacks[t] = b[1:]
            if why := self._land(tid):
                self.log(f'{tid}: did not land ({why}); out of the queue for a repair')
                self.why[tid] = why
                if 'conflict' in why:
                    self.conflicted[tid] = ()
                self.queue.evicted.append(tid)
                self._repair(tid)
                continue
            self.landed.append(tid)
            self.results[tid] = None
            self.log(f'{tid}: landed on {self.branch}')

    def _repair(self, tid: str) -> None:
        """Out of the queue: `repair` True requeues it now, None says a repair runs and `requeue` comes later,
        anything else ends it with its why in `results`."""
        got = self.repair(tid, self.why[tid]) if self.repair else False
        if got is True:
            self.requeue(tid)
        elif got is not None:
            self.results[tid] = self.why[tid]

    def requeue(self, tid: str) -> None:
        """A repaired entry back in the queue, at the back (thread-safe: a repair may end in its own thread)."""
        with self.lock:
            self.conflicted.pop(tid, None)
            self.queue.requeue(tid, urgent=self.urgent(tid))
            self.log(f'{tid}: repaired; back in the queue, at the back')

    def give_up(self, tid: str, why: str) -> None:
        """A repair that did not make it: the entry ends with `why`."""
        with self.lock:
            self.conflicted.pop(tid, None)
            if tid in self.queue.evicted:
                self.queue.evicted.remove(tid)
            self.results[tid] = why

    def tick(self) -> None:
        with self.lock:
            self._collect()
            self._do_land()
            self._start()

    def run_until_empty(self, timeout: float = 120, poll: float = 0.05) -> bool:
        end = time.time() + timeout
        while time.time() < end:
            self.tick()
            if self.empty() and not self.pool.running():
                return True
            time.sleep(poll)
        return False


# --- the run's queues (F767d1) ------------------------------------------------------------------------------
# One QueueRun per shared branch, ticked by a driver thread of its own while it holds entries. A finished task's
# merge thread (loop.finish -> merge.merge -> merge.queue_tries) adds its task and waits here for its result.

_RUNS: dict[tuple, QueueRun] = {}
_RUNS_LOCK = threading.Lock()
TICK = 1.0  # s


def run_gate_cmd(tid: str, d: Path, suites: list, full: bool) -> str:
    """The run's gate: `[run] test` whole, or the picked suites alone when test_map could place every change."""
    import shlex
    from agent_runner.state import C
    if full or not suites or not all((Path(d) / 'tests' / s).is_file() for s in suites):
        return C.run['test'] or 'true'
    return 'set -e; ' + '; '.join(f'echo "== tests/{s}"; python3 {shlex.quote("tests/" + s)}' for s in suites)


def run_queue(branch: str, make: Callable[[str], QueueRun] | None = None) -> QueueRun:
    """The branch's QueueRun (made by `make`, by default `queue_for`), its driver thread started."""
    with _RUNS_LOCK:
        from agent_runner import state
        key = (str(state.ROOT), branch)  # a test's next repo gets a queue of its own
        q = _RUNS.get(key)
        if q is None:
            q = _RUNS[key] = (make or queue_for)(branch)
            q.driver = None
        if not (q.driver and q.driver.is_alive()):
            q.driver = threading.Thread(target=_drive, args=(branch, q), name=f'merge-queue:{branch}', daemon=True)
            q.driver.start()
        return q


def _drive(branch: str, q: QueueRun) -> None:
    idle = 0
    while idle < 30:  # ends once nothing was queued for a while; run_queue starts it again
        try:
            q.tick()
        except Exception as e:  # noqa: BLE001 - one bad tick never stops the queue
            q.log(f'the merge queue of {branch}: a tick failed: {e!r}')
        idle = idle + 1 if q.empty() and not q.pool.running() and not q.queue.evicted else 0
        time.sleep(TICK)


def landing(tid: str, branch: str, make: Callable[[str], QueueRun] | None = None,
            stopping: Callable[[], bool] = lambda: False, timeout: float | None = None) -> str | None:
    """Put task/<tid> in the branch's merge queue and wait for it: None once it landed, else why not."""
    q = run_queue(branch, make)
    q.add(tid)
    end = None if timeout is None else time.time() + timeout
    while True:
        with q.lock:
            if tid in q.results:
                return q.results.pop(tid)
        if stopping() or (end is not None and time.time() > end):
            return 'the run stopped before it landed' if stopping() else 'it did not land in time'
        run_queue(branch, make)  # the driver may have ended between ticks
        time.sleep(TICK / 2)


def tries(tid: str, branch: str) -> str | None:
    """`merge.merge` through the run's merge queue: no MERGE turn, no batch. A conflict is fixed first, outside any
    lock (`fix_ahead`); then the queue gates it on its stack and lands it in queue order, and it is recorded."""
    import sys
    from agent_runner import merge as M
    if M.research_task(tid) and tid not in M.LANDED and tid not in M.WAITING and not M.research_code(tid, branch):
        M.drop_strays(tid, branch)
    if tid not in M.LANDED:
        if why := M.fix_ahead(tid, branch):
            return why
        if why := M.research_held(tid, branch):  # F36: findings only
            M.forget(tid)
            return why
        if why := landing(tid, branch):
            M.forget(tid)
            return why
    with M.MERGE:  # the bookkeeping (plan, ticks, push) one landed task at a time, as the old path's turn did
        with M.freeze.held():  # B827: a stop now lets it be recorded
            base, merged = M.LANDED.pop(tid)
            M.record_landed(tid, branch, base, merged, sys.modules[M.__name__])
        M.autorelease.auto_release_landed(branch)
        M.published(tid, branch)
        M.announce_release(base, merged)
    return None


def queue_for(branch: str) -> QueueRun:
    """The run's QueueRun for `branch`: gates under `[run] home`/gates, landing by `land.land` into LANDED, a
    failed gate or land to a repair session in a thread of its own that requeues the repaired branch."""
    from agent_runner import merge as M, state
    q = QueueRun(M.ROOT, branch, run_gate_cmd, root=Path(state.SLOTS_DIR) / 'gates',
                 land=lambda t: queue_land(t, branch), urgent=lambda t: M.critical(t, branch),
                 log=lambda s: M.log(s), ref=M.fixed, repair=lambda t, why: queue_repair(q, t, branch))
    return q


def queue_land(tid: str, branch: str) -> str | None:
    """The queue's land step: task/<tid> (or its fixed merge) onto the branch; (base, merged) kept in LANDED."""
    from agent_runner import merge as M
    sha = M.git('rev-parse', M.fixed(tid)).stdout.strip()
    base = M.git('rev-parse', branch).stdout.strip()
    M.pitch.landing([tid], base, sha)  # B1115: as batch_land: [run] approve holds it in a pitch (nothing when off)
    with M.freeze.held():
        with M.LANDING:
            why = M.land(tid, branch, sha)
        M.pitch.landed(sha, not why)
        if not why:
            M.LANDED[tid] = (base, M.git('rev-parse', branch).stdout.strip())
            M.keep_landed()
    return why


def queue_repair(q: QueueRun, tid: str, branch: str):
    """A repair session for an entry out of the queue, in a thread: None now (it requeues or gives up later),
    False when repairs are off or no agent can run one."""
    from agent_runner import merge as M
    if not M.C.run['repair_merges'] or M.agent_held():
        return False
    threading.Thread(target=_queue_repair, args=(q, tid, branch), name=f'repair:{tid}', daemon=True).start()
    return None


def _queue_repair(q: QueueRun, tid: str, branch: str) -> None:
    from agent_runner import merge as M, state
    git = M.git
    try:
        if tid in q.conflicted:  # B1135: a conflict is no failed gate: a fix session resolves it, then it requeues
            return _queue_fix(q, tid, branch, q.conflicted[tid])
        d = GP.ensure_worktree(M.ROOT, Path(state.SLOTS_DIR) / 'repair')
        git('merge', '--abort', cwd=d)
        git('checkout', '-q', '-f', '--detach', branch, cwd=d)
        if git('merge', '-q', '--no-edit', '-m', f'{tid}: merge into {branch}', M.fixed(tid), cwd=d).returncode:
            git('merge', '--abort', cwd=d)
            return _queue_fix(q, tid, branch, ())
        before = git('rev-parse', 'HEAD', cwd=d).stdout.strip()
        M.C.notes('merge-gate.log').write_text(q.out.get(tid) or q.why.get(tid, ''), encoding='utf-8')
        why = M.repair_merge(tid, branch, d)
        if why and REWROTE in why and rewrite_ok(d, before, M):  # B1135: the queue's gate judges the rewrite
            M.log(f'{tid}: the repair session rewrote the merge; taken, its gate decides')
            why = None
        if why and not why.startswith(M.FLAKE):
            return q.give_up(tid, f'{q.why.get(tid, "its gate failed")}; no repair: {why}')
        if why:  # a flake: filed, and the gate runs again on the branch as it is
            M.flaky(tid, M.flake_names(why[len(M.FLAKE):]))
        else:
            git('branch', '-f', f'task/{tid}', 'HEAD', cwd=d)
        q.requeue(tid)
    except Exception as e:  # noqa: BLE001 - a repair that crashes ends the entry with a why, never silently
        q.give_up(tid, f'the repair crashed: {e!r}')


REWROTE = 'rewrote the merge instead of committing on top'  # merge.repair_merge's why for a rewritten merge


def rewrite_ok(d: Path, before: str, M) -> bool:
    """A rewritten merge worth gating: a new commit, nothing left uncommitted, no merge left open."""
    head = M.git('rev-parse', 'HEAD', cwd=d).stdout.strip()
    return bool(head) and head != before and \
        not M.git('status', '--porcelain', '--untracked-files=no', cwd=d).stdout.strip() and \
        M.git('rev-parse', '-q', '--verify', 'MERGE_HEAD', cwd=d).returncode != 0


def _queue_fix(q: QueueRun, tid: str, branch: str, ahead: tuple, timeout: float = 6 * 3600) -> None:
    """B1135: an entry that conflicts. Those ahead of it in its stack land (or leave the queue) first, so the
    conflict is with the branch itself; then `merge.fix_ahead` gives it to a fix session (resolve, then commit),
    its merge kept as `merge.fixed`, and the entry goes back in the queue."""
    from agent_runner import merge as M
    end = time.time() + timeout
    while ahead and time.time() < end:
        with q.lock:
            left = [t for t in ahead if any(e.task == t for e in q.queue.entries)]
        if not left:
            break
        time.sleep(TICK)
    if not (M.C.run['fix_merges'] and M.C.run['fix_ahead_max']):
        return q.give_up(tid, f'{q.why.get(tid, "it conflicts with " + branch)}; fix sessions are off '
                              '([run] fix_merges, fix_ahead_max)')
    if why := M.fix_ahead(tid, branch):
        return q.give_up(tid, f'{q.why.get(tid, "it conflicts with " + branch)}; no fix: {why}')
    q.requeue(tid)
