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


def bump_only(repo, span: str) -> bool:
    """B1187: whether the diff `span` only touches files no suite needs (CHANGELOG, plan, journal, release notes)
    and `__version__` lines: a release's bump, which needs no suite (B1099, tools/test_since.py)."""
    import re
    files = _git(repo, 'diff', '--name-only', span).stdout.split()
    if not files:
        return False
    line = re.compile(r'^[-+]\s*__version__\s*=\s*[\'"][^\'"]*[\'"]\s*$')
    for f in files:
        if f == 'CHANGELOG.md' or f.startswith(('plan/', 'journal/', 'release-notes/')):
            continue
        if not f.endswith('.py'):
            return False
        r = _git(repo, 'diff', '-U0', span, '--', f)
        lines = [x for x in r.stdout.splitlines() if x[:1] in '+-' and not x.startswith(('+++', '---'))]
        if r.returncode or not lines or not all(line.match(x) for x in lines):
            return False
    return True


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


def test_runs_cap(cpus: int | None = None, load: float | None = None, setting=None) -> int:
    """F852: how many merge-queue test runs may run at once: `[run] test_runs` when set (> 0), else a quarter of
    the cores, fewer while the load average leaves less room (a quarter of the idle cores), at least 1."""
    import os
    if setting is None:
        try:
            from agent_runner.state import C
            setting = C.run.get('test_runs', 0)
        except Exception:  # noqa: BLE001 - no config loaded
            setting = 0
    try:
        if int(setting) > 0:
            return int(setting)
    except (TypeError, ValueError):
        pass
    cpus = cpus or os.cpu_count() or 4
    if load is None:
        try:
            load = os.getloadavg()[0]
        except OSError:
            load = 0.0
    return max(1, min(cpus // 4, int(max(0.0, cpus - load) // 4)))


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
                 urgent: Callable[[str], bool] = lambda t: False, can_start=None, log=print,
                 ref: Callable[[str], str] | None = None, limits: Callable[[], bool] | None = None,
                 upstream: Callable[[], str] | None = None,
                 take_up: Callable[[str, Path, str], None] | None = None,
                 land_up: Callable[[str, str], str | None] | None = None,
                 test_runs: Callable[[], int] | None = None):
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
            return no_commits.landed(tid, self.branch)
        except Exception:  # noqa: BLE001 - unknown counts as not there: the entry waits
            return False

    # --- in --------------------------------------------------------------------
    def add(self, tid: str) -> None:
        with self.lock:
            self.results.pop(tid, None)
            self.queue.add(tid, urgent=self.urgent(tid), after=after_ids(tid))
        self.log(f'{tid}: finished; in the merge queue ({self.queue.order().index(tid) + 1} of {len(self.queue.order())})')

    def empty(self) -> bool:
        return not self.queue.entries

    # --- gates -----------------------------------------------------------------
    def _prepare(self, tid: str, d: Path) -> None:
        base = self.stacks[tid]
        _git(d, 'merge', '--abort')
        if _git(d, 'checkout', '-q', '-f', '--detach', self.branch).returncode:
            raise RuntimeError(f'cannot check out {self.branch}')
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
        suites, full = test_map.pick(d, changed)
        if release_entry(tid) and bump_only(self.repo, f'{self.branch}...{self.ref(tid)}'):
            self.log(f'{tid}: the release only bumps the version and CHANGELOG; its gate runs no suite (B1099)')
            return 'true'  # B1187: the queue forced the whole gate on every release, so B1099's short gate never ran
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
                self.queue.passed(r.entry, base)
                continue
            if not self.queue.failed(r.entry, base):
                continue  # a stale gate's result
            self.out[r.entry] = r.output
            said = park_why.gate_reason(r.output)  # B1171: the failing suite and its first FAIL line
            self.why[r.entry] = 'its gate failed' + (f': {said}' if said else '')
            self.log(f'{r.entry}: its gate failed; out of the queue for a repair, the others go on')
            for e in self.queue.entries:  # restacked behind it: their old gates are worthless
                if e.state == MQ.PENDING and e.task in self.pool.running():
                    self.pool.cancel(e.task)
            self._repair(r.entry)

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
        if M.joined(files, tid, d) or not (fixwhy := M.refix(tid, branch, M.fixed(tid), files, d, msg=msg)):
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
        M.log(f'{tid}: it conflicted with the stack, not with {branch}; back in the queue', tid=tid)
        q.requeue(tid)
        return ''
    if out and (fix := red_queue.check(tid, branch, d, out)):  # F790: the shared branch fails it on its own
        return fix
    if not M.C.run['repair_merges'] or M.agent_held():
        q.give_up(tid, q.why.get(tid, 'its gate failed'))
        return ''
    M.C.notes('merge-gate.log').write_text(out or q.why.get(tid, ''), encoding='utf-8')
    from agent_runner import merge_retry  # F813: retried until a session commits a fix, not parked after one
    why = merge_retry.repair(tid, branch, d, M.C.notes('merge-gate.log'), repair_merge=M.repair_merge, git=git, log=M.log,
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


def after_ids(tid: str) -> tuple:
    """B1199: the ids `tid` names in its plan `after:` field ('all' kinds left out: releases go on either way)."""
    try:
        from agent_runner import plan as P, state as S
        ls = P.lines(S.C.todo)
        for i, line in enumerate(ls):
            m = P.ITEM.match(line)
            if m and m.group(3).rstrip('.') == tid:
                return tuple(a for a in P.fields(line).get('after', []) if a not in (P.ALL, P.LAST) and a != tid)
    except Exception:  # noqa: BLE001 - no plan here (a test): no holds
        pass
    return ()


def stale_repairs() -> set[str]:
    """B1239: the entries out of a queue for a repair with no repair session running for them: waiting for the
    repair worktree, for a fix task to land, or left by a repair thread that ended. Nothing of theirs runs, so a
    restart loses nothing: the restarted run finds them finished and not merged, and merges them again."""
    out = set()
    for q in list(_RUNS.values()):
        with q.lock:
            fixing = getattr(q, 'repairing', '')
            out |= {t for t in q.queue.evicted if t != fixing}
    return out


def restart_holders(merging) -> list:
    """B1239: the merge threads of `merging` a due restart waits for: alive, and not merely waiting on a stale
    repair (`stale_repairs`). Those used to hold the restart for ever, and with it every merge held for it."""
    stale = stale_repairs()
    return [t for t in merging if t.is_alive() and t.name.removeprefix('merge:') not in stale]
