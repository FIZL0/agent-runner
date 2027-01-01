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

from agent_runner import gate_pool as GP, merge_queue as MQ, park_why, test_map

from agent_runner.merge_run_util import RESTART_WAIT, after_ids, _git, bump_only, on, release_entry, restart_holds, restart_wait, test_runs_cap  # noqa: E402,F401 C112



class QueueRun:
    """Drives one shared branch's merge queue. `repair(tid, why)` returns True when task/<tid> was repaired (it
    requeues), `land(tid)` lands it (default: merge task/<tid> into the checked-out branch of `repo`),
    `urgent(tid)` says a red main's fix or a critical task. `gate_cmd(tid, dir, suites, full)` is the gate."""

    def __init__(self, repo: Path, branch: str, gate_cmd: Callable[[str, Path, list, bool], str], *,
                 size: int | None = None, root: Path | None = None,
                 repair: Callable[[str, str], bool] | None = None,
                 land: Callable[[str], str | None] | None = None,
                 urgent: Callable[[str], bool] = lambda t: False, can_start=None, log=print,
                 ref: Callable[[str], str] | None = None, limits: Callable[[], bool] | None = None,
                 upstream: Callable[[], str] | None = None,
                 take_up: Callable[[str, Path, str], None] | None = None,
                 land_up: Callable[[str, str], str | None] | None = None,
                 test_runs: Callable[[], int] | None = None,
                 settings: Callable[[], dict] | None = None):
        self.repo, self.branch, self.log = Path(repo), branch, log
        # B1180: the remote's commits the shared branch lacks are taken in under the entry being built
        self.upstream = upstream  # fetches and gives the remote branch's sha ('' when none)
        self._take_up = take_up or self._merge_up
        self._land_up = land_up or self._land_up_in
        self.ups: dict[str, str] = {}  # entry -> the commit (branch + remote) its stack was built on
        self._up: tuple[float, str] | None = None  # (when fetched, sha): one fetch per build round
        self.limits = limits or GP.limits_paused  # B1173: True while the usage limits pause the run
        self.queue = MQ.MergeQueue(on_main=self._on_main)  # B1199: hold an entry whose --after is not on main
        self.since_full = 0  # merges tested since the last whole gate (F769)
        self.settings = settings or _run_settings  # B1295: [run] test_since, full_gate_every, full_every_hours
        self.bases: dict[str, str] = {}  # B1295: entry -> the shared branch's tip its stack was built on
        self.full_at = 0.0  # B1295: when a whole gate last passed (0: not in this run yet)
        self.full_gates: set[str] = set()  # entries whose running gate is the whole one
        self.repair, self.urgent = repair, urgent
        self._land = land or self._merge_in
        self._gate_cmd = gate_cmd
        self.stacks: dict[str, tuple] = {}     # entry -> the stack its running gate builds
        self.waiting: list[tuple[str, tuple]] = []  # to start once a gate is free
        self.why: dict[str, str] = {}
        self.out: dict[str, str] = {}  # entry -> its failed gate's whole output, for the repair
        self.landed: list[str] = []
        self.started: dict[str, float] = {}  # F767f: entry -> when its gate started, for the run page
        self.results: dict[str, str | None] = {}  # entry -> None (landed) or why it is out for good
        self.stack_tips: dict[str, str] = {}  # B1261: entry -> its branch tip when last requeued for a stack conflict
        self.stack_held: dict[str, set] = {}  # B1261: entry -> the entries it waits to leave the queue
        self.lock = threading.RLock()
        self.ref = ref or (lambda t: f'task/{t}')
        self.test_runs = test_runs  # F852: test runs at once (None: only the pool's size and memory)
        if test_runs:
            more = can_start or GP.memory_ok
            can_start = lambda: len(self.pool.running()) < max(1, self.test_runs()) and more()  # noqa: E731
        kw = {'can_start': can_start} if can_start else {}
        from agent_runner import flake_marker as FM  # B1227: failed test files rerun alone before a repair
        self.pool = GP.GatePool(root or self.repo.parent / 'gates', self._cmd, size=size, repo=self.repo,
                                prepare=self._prepare, failures=FM.GATE_FAILURES, retest=FM.retest_cmd,
                                file_flake=self._flake, **kw)
        self.queue.depth = self.stack_max()  # B1330/F913: a failure re-gates at most this many

    def stack_max(self) -> int | None:
        """F913: entries stacked (gated) at once: [run] stack_max, 0 = gates_max (the pool's size); at least 2."""
        try:
            n = int(self.settings().get('stack_max') or 0)
        except (TypeError, ValueError):
            n = 0
        return max(2, n or self.pool.size or 0) or None

    def _flake(self, name: str, tid: str) -> None:
        """B1227: a test file that failed in `tid`'s gate and passed alone: noted, and the entry keeps its place."""
        from agent_runner import flake_marker as FM
        FM.record(self.repo / '.runner' / 'flakes.jsonl', name, tid)
        self.log(f'{tid}: {name} failed in the gate and passed alone; a flake, the task keeps its place')
        if self.repair:  # the run's queue (not a bare test queue) also hands it to the flake list
            GP._file_flake(name, tid)
            FM.queue_fixes(self.repo / '.runner' / 'flakes.jsonl', *FM.plan_hooks(self.repo), log=self.log)  # F853

    def _on_main(self, tid: str) -> bool:
        """B1199: a commit of `tid`'s own is on the branch (a ticked box alone is not enough)."""
        try:
            from agent_runner import no_commits
            if no_commits.landed(tid, self.branch):
                return True
        except Exception:  # noqa: BLE001 - unknown counts as not there: the entry waits
            pass
        return self._never_coming(tid)

    def _never_coming(self, tid: str) -> bool:
        """B1263: an after: task with no task branch and no place in this queue (ticked with no commits of its own,
        or landed under another id) can never arrive: waiting on it held the entry for ever, silently."""
        if any(e.task == tid for e in self.queue.entries) or tid in self.queue.evicted \
                or tid in getattr(self, 'stack_held', {}):
            return False
        ref = f'refs/heads/{self.ref(tid)}'
        if _git(self.repo, 'rev-parse', '--verify', '--quiet', ref).returncode == 0:
            # B1379: a branch at or behind the shared branch holds nothing of its own that can still come
            if _git(self.repo, 'merge-base', '--is-ancestor', ref, self.branch).returncode:
                return False
            self.log(f'{tid}: its task branch holds nothing of its own beyond {self.branch} and it is not in the '
                     'merge queue; the tasks after it do not wait for it')
            return True
        self.log(f'{tid}: has no task branch and is not in the merge queue; the tasks after it do not wait for it')
        return True

    # --- in --------------------------------------------------------------------
    def add(self, tid: str) -> None:
        with self.lock:
            self.results.pop(tid, None)
            self.queue.add(tid, urgent=self.urgent(tid), after=after_ids(tid))
            held = self.queue.held(tid)  # B1379: a held entry says what it waits for, not nothing
        self.log(f'{tid}: finished; in the merge queue ({self.queue.order().index(tid) + 1} of {len(self.queue.order())})'
                 + (f'; waits for {", ".join(held)} to land first (after:)' if held else ''))

    def empty(self) -> bool:
        return not self.queue.entries and not getattr(self, 'stack_held', None)

    def hold_for_stack(self, tid: str) -> None:
        """B1261: an entry that conflicted with the stack again with no new commit waits, out of the queue, until
        the entries now in the queue have left it (landed or out); requeued at once when there are none."""
        with self.lock:
            ahead = {e.task for e in self.queue.entries if not (e.after and self.queue.held(e.task))}
            if not ahead:
                # B1361: no stack left, so the clash is with the branch itself; requeued once, then held
                done = self.__dict__.setdefault('stack_alone', set())
                if tid not in done:
                    done.add(tid)
                    self.requeue(tid)
                    return
                if tid in self.results:
                    return  # held already: said once
                out = self.out.get(tid, '') or self.why.get(tid, '')
                self.log(f'{tid}: it conflicts with {self.branch} again with no stack ahead (no stack to wait for); '
                         f'held out of the queue: {out.strip()[-300:]}')
                self.give_up(tid, f'it conflicts with {self.branch} itself, not a stack ({out.strip()[-300:]})')
                return
            self.stack_held[tid] = ahead
            self.log(f'{tid}: it conflicts with the stack again; waits for {", ".join(sorted(ahead))} to leave the queue')

    def _free_stack_held(self) -> None:
        """B1261: entries held by `hold_for_stack` whose stack has left the queue go back in."""
        held = getattr(self, 'stack_held', {})
        now = {e.task for e in self.queue.entries}
        for tid in [t for t, a in held.items() if not a & now]:
            del held[tid]
            self.requeue(tid)

    # --- gates -----------------------------------------------------------------
    def _prepare(self, tid: str, d: Path) -> None:
        base = self.stacks[tid]
        _git(d, 'merge', '--abort')
        if _git(d, 'checkout', '-q', '-f', '--detach', self.branch).returncode:
            raise RuntimeError(f'cannot check out {self.branch}')
        self.bases[tid] = _git(d, 'rev-parse', 'HEAD').stdout.strip()  # B1295: passed its gate to land there
        self.ups.pop(tid, None)
        if (up := self._remote()) and _git(d, 'merge-base', '--is-ancestor', up, 'HEAD').returncode:
            self._take_up(tid, d, up)  # raises when it conflicts: the entry goes to a repair
            self.ups[tid] = _git(d, 'rev-parse', 'HEAD').stdout.strip()
            self.log(f'{tid}: the remote had commits {self.branch} did not; merged in, so the gate tests them together')
        for t in (*base, tid):
            r = _git(d, 'merge', '-q', '--no-edit', '-m', f'{t}: queued merge', self.ref(t))
            if r.returncode:
                _git(d, 'merge', '--abort')
                raise RuntimeError(f'task/{t} conflicts with the stack ({r.stdout.strip()[-200:]})')

    UP_FRESH = 60.0  # s: a fetch serves every build started this long after it

    def _remote(self) -> str:
        """B1180: the remote branch's sha, fetched at most once per UP_FRESH (once per build round, not per tick)."""
        if not self.upstream:
            return ''
        with self.lock:
            if self._up and time.time() - self._up[0] < self.UP_FRESH:
                return self._up[1]
            try:
                sha = self.upstream() or ''
            except Exception as e:  # noqa: BLE001 - a failed fetch builds without the remote, and says so
                self.log(f'could not fetch the remote of {self.branch}: {e!r}')
                sha = ''
            self._up = (time.time(), sha)
            return sha

    def _merge_up(self, tid: str, d: Path, up: str) -> None:
        r = _git(d, 'merge', '-q', '--no-edit', '-m', f'Merge the remote into {self.branch}', up)
        if r.returncode:
            _git(d, 'merge', '--abort')
            raise RuntimeError(f'the remote {self.branch} has moved and conflicts with it ({r.stdout.strip()[-200:]})')

    def _land_up_in(self, tid: str, sha: str) -> str | None:
        r = _git(self.repo, 'merge', '-q', '--no-edit', '-m', f'Merge the remote into {self.branch}', sha)
        if r.returncode:
            _git(self.repo, 'merge', '--abort')
            return 'conflict'
        return None

    def _cmd(self, tid: str, d: Path) -> str:
        changed = _git(self.repo, 'diff', '--name-only', f'{self.branch}...{self.ref(tid)}').stdout.split()
        if release_entry(tid) and bump_only(self.repo, f'{self.branch}...{self.ref(tid)}'):
            self.log(f'{tid}: the release only bumps the version and CHANGELOG; its gate runs no suite (B1099)')
            return 'true'  # B1187: the queue forced the whole gate on every release, so B1099's short gate never ran
        cfg = self.settings() or {}
        if cfg.get('merge_test', True) is False:
            self.log(f'{tid}: [run] merge_test is off (rapid mode): the merge runs no test gate (F906)')
            return 'true'
        try:
            every = int(cfg.get('full_gate_every', test_map.FULL_GATE_EVERY))
        except (TypeError, ValueError):
            every = test_map.FULL_GATE_EVERY
        try:
            hours = float(cfg.get('full_every_hours', 0) or 0)
        except (TypeError, ValueError):
            hours = 0.0
        since = str(cfg.get('test_since') or '')
        due = release_entry(tid) or test_map.full_gate_due(self.since_full, every)  # F767e: a release is whole
        if since and hours and (not self.full_at or time.time() - self.full_at > hours * 3600):
            due = True  # B1295: test_since's daily whole run, for what a selection misses
        base = self.bases.get(tid, '')
        if since and not due and base and tid not in self.ups and not _git(d, 'cat-file', '-e', base + '^{commit}').returncode:
            # B1295: the queue honours [run] test_since, on the shared branch's tip (it only moves on a passed gate)
            self.since_full += 1
            self.full_gates.discard(tid)
            self._note_suites(tid, changed, None)
            self.log(f'{tid}: the gate tests what changed since {base[:9]} ([run] test_since replaces [run] test here: it runs the '
                     'checks it names)')
            return since.replace('{base}', base)
        suites, full = test_map.pick(d, changed)
        if due:
            suites, full = test_map.suites(d), True
        self.since_full = 0 if full else self.since_full + 1
        (self.full_gates.add if full else self.full_gates.discard)(tid)
        self._note_suites(tid, changed, None if full else suites)
        if not full and suites and suites[0].startswith(test_map.CARGO):
            self.log(f'{tid}: only Rust integration tests changed; the gate narrows `cargo test` to '
                     f'{", ".join(s.split(":", 2)[2] for s in suites)} and runs the rest of [run] test whole')
        return self._gate_cmd(tid, d, suites, full)

    def _note_suites(self, tid: str, changed: list, suites) -> None:
        """B1330: what the entry's gate covers, so a failure ahead keeps a disjoint pass."""
        try:
            e = self.queue._get(tid)
        except KeyError:
            return
        e.files, e.suites = tuple(changed), (tuple(suites) if suites is not None else None)

    def _start(self) -> None:
        self.queue.depth = self.stack_max()  # F913: a changed [run] stack_max counts from the next start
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
                self.started[tid] = time.time()
        self.waiting = list(dict.fromkeys(keep))

    def _collect(self) -> None:
        for r in self.pool.collect():
            if r.status == 'paused':
                continue  # B1173: `_limits` starts it again once the limits lift
            if r.status == 'cancelled':
                continue
            base = self.stacks.get(r.entry)
            if base is None:
                continue
            if r.status == 'pass':
                if r.entry in self.full_gates:
                    self.full_at = time.time()  # B1295: test_since's whole-run clock
                self.queue.passed(r.entry, base)
                continue
            got = self.queue.failed(r.entry, base)
            if got:
                self.fix_first()  # B1326: a failure may be a red main: its queued fix goes ahead of the stack
            if got == 'wait':  # B1270: failed on entries ahead not passed yet: blamed only once they pass
                self.out[r.entry] = r.output
                self.log(f'{r.entry}: its gate failed on {", ".join(base)}, not yet passed; it keeps its place '
                         'and is tested again without any of them that fails')
                continue
            if not got:
                continue  # a stale gate's result
            self._evicted(r.entry, r.output)
        for tid in self.queue.confirm():  # B1270: every entry ahead passed: the failure was its own
            self._evicted(tid, self.out.get(tid, ''))

    def fix_first(self, tids=None) -> list:
        """B1326: a gate failed, and main may be what fails: every queued critical entry (or `tids`, e.g. a task
        moved to the top) behind entries not yet passed moves ahead of them, so it is gated alone on main (plus
        only what already passed) and lands first. The stacks behind it are rebuilt on it; their gates cancelled.
        Without this the fix waited at the back while every stack ahead failed on the red main, one round each."""
        with self.lock:
            ents = self.queue.entries
            front = next((i for i, e in enumerate(ents) if e.state != MQ.PASSED), len(ents))
            want = set(tids or ())
            moved = []
            for e in list(ents[front:]):
                if e.task in want or e.urgent or (tids is None and e.state == MQ.PENDING and self._urgent_now(e)):
                    if e.after and self.queue.held(e.task):
                        continue  # waits on a task not landed: it cannot go alone
                    moved.append(e)
            if not moved or [e.task for e in ents[front:front + len(moved)]] == [e.task for e in moved]:
                return []
            for e in moved:
                ents.remove(e)
                e.urgent = True
            ents[front:front] = moved
            for e in ents[front:]:
                if e.state != MQ.PASSED and e.base != self.queue.ahead(e.task):
                    if e.task in self.pool.running():
                        self.pool.cancel(e.task)
                    e.state, e.base = MQ.PENDING, None
            self.log(f'{", ".join(e.task for e in moved)}: a gate failed; gated alone on {self.branch} '
                     'ahead of the stack, in case it fixes the failure')
            return [e.task for e in moved]

    def _urgent_now(self, e) -> bool:
        try:
            return bool(self.urgent(e.task))  # made critical while it waited
        except Exception:  # noqa: BLE001 - an unreadable plan changes nothing
            return False

    def _evicted(self, tid: str, output: str) -> None:
        self.out[tid] = output
        said = park_why.gate_reason(output)  # B1171: the failing suite and its first FAIL line
        self.why[tid] = 'its gate failed' + (f': {said}' if said else '')
        self.log(f'{tid}: its gate failed; out of the queue for a repair, the others go on')
        for e in self.queue.entries:  # restacked behind it: their old gates are worthless
            if e.state == MQ.PENDING and e.task in self.pool.running():
                self.pool.cancel(e.task)
        if self._spinning(tid, output):
            return
        self._repair(tid)

    SPIN_TRIES, SPIN_WINDOW = 3, 600.0  # B1361: evictions with no new commit within this many seconds park it

    def _spinning(self, tid: str, output: str) -> bool:
        """B1361: the guard against a requeue loop, whatever its cause: an entry evicted SPIN_TRIES times within
        SPIN_WINDOW with no new commit on its branch is parked (its why holds the gate output); logged once."""
        tip = _git(self.repo, 'rev-parse', '-q', '--verify', self.ref(tid)).stdout.strip()
        now = time.time()
        seen = self.__dict__.setdefault('evictions', {})
        last = [(t, s) for t, s in seen.get(tid, []) if s == tip and now - t < self.SPIN_WINDOW]
        seen[tid] = last + [(now, tip)]
        if len(seen[tid]) < self.SPIN_TRIES:
            return False
        del seen[tid]
        said = (output or self.why.get(tid, '')).strip()[-400:]
        self.log(f'{tid}: evicted {self.SPIN_TRIES} times in {int(self.SPIN_WINDOW // 60)} minutes with no new commit; '
                 f'parked instead of requeued again. Gate output: {said}')
        self.give_up(tid, f'{self.why.get(tid, "its gate failed")}; evicted {self.SPIN_TRIES} times with no new commit '
                          f'(gate output: {said})')
        return True

    def _merge_in(self, tid: str) -> str | None:
        r = _git(self.repo, 'merge', '-q', '--no-ff', '--no-edit', '-m', f'{tid}: merged by the queue', self.ref(tid))
        if r.returncode:
            _git(self.repo, 'merge', '--abort')
            return 'conflict'
        return None

    def _do_land(self) -> None:
        for tid in self.queue.land():
            for t, b in list(self.stacks.items()):  # main now holds it: as the queue drops it from bases
                if b and b[0] == tid:
                    self.stacks[t] = b[1:]
            up = self.ups.pop(tid, '')
            if up and _git(self.repo, 'merge-base', '--is-ancestor', up, self.branch).returncode and \
                    (why := self._land_up(tid, up)):  # B1180: the remote's commits it was gated with land first
                why = f'the remote commits it was tested with did not land ({why})'
            else:
                why = self._land(tid)
            if why:
                self.log(f'{tid}: did not land ({why}); out of the queue for a repair')
                self.why[tid] = why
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
            self.queue.requeue(tid, urgent=self.urgent(tid))
            self.log(f'{tid}: repaired; back in the queue, at the back')

    def give_up(self, tid: str, why: str) -> None:
        """A repair that did not make it: the entry ends with `why`."""
        with self.lock:
            if tid in self.queue.evicted:
                self.queue.evicted.remove(tid)
            self.results[tid] = why

    def state(self) -> dict:
        """F767f: the queue for the run state's `merge_queue`: entries in order (an entry out for repair last,
        as 'repair') and how many gates run at once; ui_model_mqueue.merge_queue_rows reads it."""
        with self.lock:
            started = getattr(self, 'started', {})
            ent = [{'id': e.task, 'state': e.state, 'since': started.get(e.task) if e.state == MQ.TESTING else None}
                   for e in self.queue.entries]
            for x, e in zip(ent, self.queue.entries):  # B1257: status names what a held entry waits for
                if e.state == MQ.DOUBT:  # B1270: a stacked failure waits for the entries ahead to pass
                    x['state'], x['waits'] = MQ.PENDING, [t for t in e.base if t in self.queue.order()]
                if e.state == MQ.PENDING and e.after and (w := self.queue.held(e.task)):
                    x['waits'] = list(w)
            if getattr(self.pool, 'paused', ''):  # B1173: a paused gate says so, not a climbing minute count
                for x in ent:
                    if x['state'] == MQ.TESTING:
                        x['since'], x['paused'] = None, True
            for x in ent:  # F852: started by the queue, held back by the cap on test runs at once
                if x['state'] == MQ.TESTING and x['id'] in self.waiting and x['id'] not in self.pool.running():
                    x['wait'] = True
            fixing = getattr(self, 'repairing', '')  # B1224
            ent += [{'id': t, 'state': 'repair', 'since': None, **({'repairing': True} if t == fixing else {})}
                    for t in self.queue.evicted]
        return {'entries': ent, 'gates': self.pool.size}

    def _limits(self) -> bool:
        """B1185: gates and landing need no model, so they go on while the usage limits hold (B1173 paused them,
        and finished work sat for hours); only repair, fix and conflict sessions wait (`GP.wait_limits`, B1175).
        A gate's time cap keeps one from running on for ever. A pool paused anyway starts its gates again here.
        Always False: no gate is held back."""
        if self.pool.paused:
            for tid in self.pool.resume():
                if tid not in self.waiting:
                    self.waiting.append(tid)
                    self.log(f'{tid}: its gate runs again')
        return False

    def tick(self) -> None:
        with self.lock:
            self._collect()
            self._do_land()
            self._free_stack_held()
            if not self._limits():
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


def run_state() -> dict:
    """F767f: this run's merge queues as one, for the run state (`merge_queue`); {} when none holds entries."""
    from agent_runner import state
    ent, gates = [], 0
    for (root, _b), q in list(_RUNS.items()):
        if root == str(state.ROOT):
            s = q.state()
            ent += s['entries']
            gates += s['gates'] if s['entries'] else 0
    return {'entries': ent, 'gates': gates} if ent else {}


def _run_settings() -> dict:
    """[run] as loaded, {} when no settings are (a test's bare queue)."""
    try:
        from agent_runner.state import C
        return dict(C.run)
    except Exception:  # noqa: BLE001 - no settings loaded: the defaults
        return {}


def run_gate_cmd(tid: str, d: Path, suites: list, full: bool) -> str:
    """The run's gate: `[run] test` whole, or the picked suites alone when test_map could place every change."""
    import shlex
    from agent_runner.state import C
    if not C.run.get('merge_test', True):  # T319: rapid mode (F905) merges untested in the merge queue too
        return 'true'
    if not full and suites and suites[0].startswith(test_map.CARGO):  # B1295: narrow `cargo test`, nothing else
        return test_map.cargo_narrow(C.run['test'] or '', suites) or C.run['test'] or 'true'
    if full or not suites or not all((Path(d) / 'tests' / s).is_file() for s in suites):
        return C.run['test'] or 'true'
    # F889: stop at the first failing suite and name it, so the gate frees at once and the repair knows the suite
    return '; '.join(f'echo "== tests/{s}"; python3 {shlex.quote("tests/" + s)} || '
                     f'{{ echo "FAILED or timed out: tests/{s}"; exit 1; }}' for s in suites)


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
            take_moves(q)  # after the tick: a first tick at once, as before F888 (tests time on it)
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
    from agent_runner import merge as M, merge_fixable as MF
    if M.research_task(tid) and tid not in M.LANDED and tid not in M.WAITING and not M.research_code(tid, branch):
        M.drop_strays(tid, branch)
    if tid not in M.LANDED:
        if why := M.fix_ahead(tid, branch):
            return MF.conflict_redo(tid, why)  # B1126: a first conflict starts again fresh, nobody asked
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
                 log=lambda s: M.log(s), ref=M.fixed, repair=lambda t, why: queue_repair(q, t, branch),
                 upstream=lambda: queue_upstream(branch), take_up=lambda t, d, up: queue_take_up(t, branch, d, up),
                 land_up=lambda t, sha: queue_land_up(t, branch, sha), test_runs=test_runs_cap)
    return q


def queue_upstream(branch: str) -> str:
    """B1180: fetch the push remote's `branch`; its sha, or '' when there is no remote to push to."""
    from agent_runner import merge as M
    remote = M.C.push_remote
    if not (M.C.push_merge and remote) or M.git('remote', 'get-url', remote).returncode:
        return ''
    if (got := M._net(M.ROOT)('fetch', '-q', remote, branch)).returncode:
        M.log(f'could not fetch {remote}/{branch} to take it in before the gate: '
              f'{(got.stderr.strip().splitlines() or ["no message"])[-1][:200]}')
    r = M.git('rev-parse', '-q', '--verify', f'refs/remotes/{remote}/{branch}')
    return r.stdout.strip() if not r.returncode else ''


def queue_take_up(tid: str, branch: str, d: Path, up: str) -> None:
    """B1180: the remote's commits into the gate's build, as batch_build takes them: renumbered, joined, a
    conflict to a fix session; raises with why when it cannot (the entry goes to a repair)."""
    from agent_runner import merge as M
    msg = f'Merge {M.C.push_remote}/{branch} into {branch}'
    M.renumber_upstream(d, up, tid)
    if (files := M.merge_into(d, up, msg)) is None:
        raise RuntimeError(f'git refused to merge {M.C.push_remote}/{branch} into the build of task/{tid}')
    if files and not M.joined(files, tid, d) and (why := M.refix(tid, branch, up, files, d, msg=msg)):
        raise RuntimeError(f'{M.C.push_remote}/{branch} has moved and conflicts with it: {why}')


def queue_land_up(tid: str, branch: str, sha: str) -> str | None:
    """B1180: the remote's commits an entry was gated with onto the branch, before the entry itself."""
    from agent_runner import merge as M
    with M.freeze.held():
        with M.LANDING:
            return M.land(tid, branch, sha)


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
    """An entry out of the queue, in a thread: None (it requeues or gives up later). F790: first, a failure the
    shared branch has on its own holds it for the fix filed for that; else a repair session, unless repairs are
    off or no agent can run one (it gives up)."""
    threading.Thread(target=_queue_repair, args=(q, tid, branch), name=f'repair:{tid}', daemon=True).start()
    return None


REPAIR_DIR = threading.Lock()  # F790: one user of the repair worktree at a time
STACK = 'conflicts with the stack'  # B1196: the gate's why when another queued task's merge clashed


def _queue_repair(q: QueueRun, tid: str, branch: str) -> None:
    from agent_runner import red_queue
    try:
        with REPAIR_DIR:
            q.repairing = tid  # B1224: the one entry in a repair session; the rest wait for the worktree
            try:
                fix = _repair_in(q, tid, branch)
            finally:
                q.repairing = ''
        if fix:  # F790: waits outside the worktree's lock
            red_queue.wait_fix(tid, fix, branch)
            q.requeue(tid)
    except Exception as e:  # noqa: BLE001 - a repair that crashes ends the entry with a why, never silently
        q.give_up(tid, f'the repair crashed: {e!r}')


def _repair_in(q: QueueRun, tid: str, branch: str) -> str:
    """`_queue_repair` in the repair worktree: the fix task to wait for (F790), else '' once it requeued or gave up."""
    from agent_runner import merge as M, state
    from agent_runner import red_queue
    git = M.git
    d = GP.ensure_worktree(M.ROOT, Path(state.SLOTS_DIR) / 'repair')
    git('merge', '--abort', cwd=d)
    git('checkout', '-q', '-f', '--detach', branch, cwd=d)
    if (up := q._remote()) and git('merge-base', '--is-ancestor', up, 'HEAD', cwd=d).returncode:
        try:  # B1180: the repair works on what the gate built: the branch with the remote's commits
            q._take_up(tid, d, up)
        except RuntimeError as e:
            git('merge', '--abort', cwd=d)
            q.give_up(tid, str(e))
            return ''
    msg, fixwhy = f'{tid}: merge into {branch}', ''
    files = M.merge_into(d, M.fixed(tid), msg, tid)
    if files:  # F816: a conflict goes to a fix session first, as `queue_take_up` does
        GP.wait_limits(q.limits, log=M.log)  # B1185: a fix session needs the model: it waits for the reset
        if M.joined(files, tid, d) or not (fixwhy := in_session(q, tid, lambda: M.refix(tid, branch, M.fixed(tid), files, d, msg=msg))):
            git('branch', '-f', f'task/{tid}', 'HEAD', cwd=d)
            M.log(f'{tid}: its conflict with {branch} was fixed; back in the queue', tid=tid)
            q.requeue(tid)
            return ''
        files = None
    if files is None:
        git('merge', '--abort', cwd=d)
        from agent_runner import merge_fixable as MF  # B1126: then the task starts again fresh, nobody asked
        why = q.why.get(tid, 'it conflicts with ' + branch)
        q.give_up(tid, MF.conflict_redo(tid, why + (f'; its fix session did not fix it: {fixwhy}' if fixwhy else '')))
        return ''
    out = q.out.pop(tid, '')
    if STACK in out or STACK in q.why.get(tid, ''):  # B1196: it merges cleanly on main: its gate runs again
        tip = git('rev-parse', '-q', '--verify', q.ref(tid) if hasattr(q, 'ref') else f'task/{tid}', cwd=d).stdout.strip()
        tips = q.__dict__.setdefault('stack_tips', {})
        if tip and tips.get(tid) == tip and hasattr(q, 'hold_for_stack'):  # B1261: same commit, same clash: no loop
            q.hold_for_stack(tid)
            return ''
        tips[tid] = tip
        M.log(f'{tid}: it conflicted with the stack, not with {branch}; back in the queue', tid=tid)
        q.requeue(tid)
        return ''
    if out and (fix := red_queue.check(tid, branch, d, out, base=getattr(q, 'bases', {}).get(tid, ''))):  # F790: the shared branch fails it on its own
        return fix
    if not M.C.run['repair_merges'] or M.agent_held():
        q.give_up(tid, q.why.get(tid, 'its gate failed'))
        return ''
    M.C.notes('merge-gate.log').write_text(out or q.why.get(tid, ''), encoding='utf-8')
    from agent_runner import merge_retry  # F813: retried until a session commits a fix, not parked after one
    why = merge_retry.repair(tid, branch, d, M.C.notes('merge-gate.log'), repair_merge=lambda *a: in_session(q, tid, lambda: M.repair_merge(*a)), git=git, log=M.log,
                              hold=lambda: GP.wait_limits(q.limits, log=M.log), rerun=True,
                              final=lambda w: red_queue.mains_own_said(M.C.notes('fixer.log').read_text(encoding='utf-8', errors='replace').rsplit('\n=== ', 1)[-1], branch) is not None if M.C.notes('fixer.log').exists() else False)
    if why and (fix := red_queue.said_mains_own(tid, branch, out or q.why.get(tid, ''), why)):
        return fix  # B1170: the repair session says the failure is the shared branch's own: held, not parked
    if why and not why.startswith(M.FLAKE):
        q.give_up(tid, f'{q.why.get(tid, "its gate failed")}; no repair: {why}')
        return ''
    if why:  # a flake: filed, and the gate runs again on the branch as it is
        M.flaky(tid, M.flake_names(why[len(M.FLAKE):]))
    else:
        git('branch', '-f', f'task/{tid}', 'HEAD', cwd=d)
    q.requeue(tid)
    return ''


def move_top(tid: str) -> list:
    """F888: `plan move ID top` on a task waiting in this run's merge queue: it is gated alone next and lands
    first (fix_first). The queues it moved in, by branch; [] when no queue of this repo holds it."""
    from agent_runner import state
    moved = []
    for (root, b), q in list(_RUNS.items()):
        if root == str(state.ROOT) and tid in q.queue.order() and q.fix_first([tid]):
            moved.append(b)
    if not moved:  # F888: `plan move` runs in a process of its own: the run's queue takes the move on its next tick
        try:
            p = Path(state.ROOT) / '.runner' / 'move-top'
            p.mkdir(parents=True, exist_ok=True)
            (p / tid).write_text('')
        except OSError:
            pass
    return moved


def take_moves(q: QueueRun) -> list:
    """F888: the `plan move ID top` marks of this repo whose task waits in `q`: gated alone next (fix_first)."""
    from agent_runner import state
    p = Path(state.ROOT) / '.runner' / 'move-top'
    if not p.is_dir():
        return []
    queued = set(q.queue.order())
    want = [f.name for f in p.iterdir() if f.name in queued]
    for t in want:
        (p / t).unlink(missing_ok=True)
    return q.fix_first(want) if want else []


def stale_repairs() -> set[str]:
    """B1239: the entries out of a queue for a repair with no repair session running for them: waiting for the
    repair worktree, for a fix task to land, or left by a repair thread that ended. Nothing of theirs runs, so a
    restart loses nothing: the restarted run finds them finished and not merged, and merges them again."""
    out = set()
    for q in list(_RUNS.values()):
        with q.lock:
            fixing = getattr(q, 'in_session', '')  # B1312: a session runs, not merely the repair thread
            out |= {t for t in q.queue.evicted if t != fixing}
    return out


def in_session(q: QueueRun, tid: str, run: Callable):
    """B1312: `run()` (a fix or repair session for `tid`), marked so that `stale_repairs` leaves `tid` out while it
    runs. The repair thread's other steps (a fetch, a check of main, a wait for the usage limits) hold no restart."""
    q.in_session = tid  # one attribute write: no lock (a test's fake queue has none)
    try:
        return run()
    finally:
        q.in_session = ''


def restart_holders(merging) -> list:
    """B1239: the merge threads of `merging` a due restart waits for: alive, and not merely waiting on a stale
    repair (`stale_repairs`). Those used to hold the restart for ever, and with it every merge held for it."""
    stale = stale_repairs()
    return [t for t in merging if t.is_alive() and t.name.removeprefix('merge:') not in stale]
