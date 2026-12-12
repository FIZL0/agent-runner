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


class QueueRun:
    """Drives one shared branch's merge queue. `repair(tid, why)` returns True when task/<tid> was repaired (it
    requeues), `land(tid)` lands it (default: merge task/<tid> into the checked-out branch of `repo`),
    `urgent(tid)` says a red main's fix or a critical task. `gate_cmd(tid, dir, suites, full)` is the gate."""

    def __init__(self, repo: Path, branch: str, gate_cmd: Callable[[str, Path, list, bool], str], *,
                 size: int | None = None, root: Path | None = None,
                 repair: Callable[[str, str], bool] | None = None,
                 land: Callable[[str], str | None] | None = None,
                 urgent: Callable[[str], bool] = lambda t: False, can_start=None, log=print):
        self.repo, self.branch, self.log = Path(repo), branch, log
        self.queue = MQ.MergeQueue()
        self.repair, self.urgent = repair, urgent
        self._land = land or self._merge_in
        self._gate_cmd = gate_cmd
        self.stacks: dict[str, tuple] = {}     # entry -> the stack its running gate builds
        self.waiting: list[tuple[str, tuple]] = []  # to start once a gate is free
        self.why: dict[str, str] = {}
        self.landed: list[str] = []
        self.started: dict[str, float] = {}
        kw = {'can_start': can_start} if can_start else {}
        self.pool = GP.GatePool(root or self.repo.parent / 'gates', self._cmd, size=size, repo=self.repo,
                                prepare=self._prepare, **kw)

    # --- in --------------------------------------------------------------------
    def add(self, tid: str) -> None:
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
            r = _git(d, 'merge', '-q', '--no-edit', '-m', f'{t}: queued merge', f'task/{t}')
            if r.returncode:
                _git(d, 'merge', '--abort')
                raise RuntimeError(f'task/{t} conflicts with the stack ({r.stdout.strip()[-200:]})')

    def _cmd(self, tid: str, d: Path) -> str:
        changed = _git(self.repo, 'diff', '--name-only', f'{self.branch}...task/{tid}').stdout.split()
        suites, full = test_map.pick(d, changed)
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
            else:
                self.started[tid] = time.time()  # F767f: the run page says how long its gate runs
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
            self.why[r.entry] = r.output.strip().splitlines()[-1:] and r.output.strip().splitlines()[-1] or 'failed'
            self.log(f'{r.entry}: its gate failed; out of the queue for a repair, the others go on')
            for e in self.queue.entries:  # restacked behind it: their old gates are worthless
                if e.state == MQ.PENDING and e.task in self.pool.running():
                    self.pool.cancel(e.task)
            if self.repair and self.repair(r.entry, self.why[r.entry]):
                self.queue.requeue(r.entry, urgent=self.urgent(r.entry))
                self.log(f'{r.entry}: repaired; back in the queue, at the back')

    def _merge_in(self, tid: str) -> str | None:
        r = _git(self.repo, 'merge', '-q', '--no-ff', '--no-edit', '-m', f'{tid}: merged by the queue', f'task/{tid}')
        if r.returncode:
            _git(self.repo, 'merge', '--abort')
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
                self.queue.evicted.append(tid)
                if self.repair and self.repair(tid, why):
                    self.queue.requeue(tid, urgent=self.urgent(tid))
                continue
            self.landed.append(tid)
            self.log(f'{tid}: landed on {self.branch}')

    def state(self) -> dict:
        """F767f: the queue for the run state's `merge_queue`: entries in order (an entry out for repair last,
        as 'repair') and how many gates run at once; ui_model_queue.merge_queue_rows reads it."""
        ent = [{'id': e.task, 'state': e.state, 'since': self.started.get(e.task) if e.state == MQ.TESTING else None}
               for e in self.queue.entries]
        ent += [{'id': t, 'state': 'repair', 'since': None} for t in self.queue.evicted]
        return {'entries': ent, 'gates': self.pool.size}

    def tick(self) -> None:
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
