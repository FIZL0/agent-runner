"""F767c: the gate pool: up to `[run] gates_max` gates at once, each in a kept worktree gate1..N.

Each gate worktree stays between entries, so its builds stay warm. An entry is started on a free gate, can be
cancelled (when an entry ahead of it fails), and its result collected. A failing test gets one rerun alone
before it counts; a pass on that rerun is a flake: reported, filed once, and the entry does not fail.

The pool takes its commands as callables, so the merge queue (and the tests) say what a gate runs.
`gates_max` is read here with its default (F767g adds the key to config.py).
"""
from __future__ import annotations

import json
import os
import socket
import time
import re
import signal
import subprocess
import threading
import weakref
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable


def gates_max_default() -> int:
    """Half the cores, at least one."""
    return max(1, (os.cpu_count() or 2) // 2)


def _run_setting(key: str):
    """B1258: `[run] <key>` from the run's loaded Config (state.C), or None when no Config is loaded (a test, a
    bare import). Anything else wrong is raised, never swallowed."""
    from . import state
    C = state.C
    return None if C is None else C.run.get(key)


def gates_max() -> int:
    v = _run_setting('gates_max')
    try:
        return max(1, int(v)) if v else gates_max_default()
    except (TypeError, ValueError):
        return gates_max_default()


def memory_ok() -> bool:
    """`[run] before_start` passes (it is the run's memory check), or there is none."""
    if not _run_setting('before_start'):
        return True
    from . import merge
    return not merge.before_start_fails()


GATE_MAX_MINUTES = 90  # B1173: no gate runs longer than this, unless `[run] gate_max_minutes` says otherwise


def gate_cap() -> float:
    """B1173: the most seconds one gate may run (`[run] gate_max_minutes`, default GATE_MAX_MINUTES)."""
    try:
        from .state import C
        v = C.run.get('gate_max_minutes')
    except Exception:  # noqa: BLE001 - no config loaded
        v = None
    try:
        return max(1.0, float(v)) * 60 if v else GATE_MAX_MINUTES * 60.0
    except (TypeError, ValueError):
        return GATE_MAX_MINUTES * 60.0


def limits_paused() -> bool:
    """B1173: the run is paused for the usage limits: some slot is suspended until the limit resets (cap_hold's
    `<tid>.suspended` marks in the notes, still in the future)."""
    import json
    import time
    try:
        from . import state
        d = state.C.notes('x').parent
        now = time.time()
        for f in d.glob('*.suspended'):
            try:
                if float(json.loads(f.read_text(encoding='utf-8'))['until']) > now:
                    return True
            except (OSError, ValueError, KeyError, TypeError):
                continue
    except Exception:  # noqa: BLE001 - no run loaded (a test, a bare import)
        return False
    return False


def run_paused() -> bool:
    """B1362a: the person paused the run (`p`, or another run's PAUSE file), and no stop forces it on."""
    try:
        from . import state
        if not state.PAUSED[0]:
            return False
    except Exception:  # noqa: BLE001 - no run loaded
        return False
    try:
        return not state.forced()
    except Exception:  # noqa: BLE001 - no Config loaded: nothing forces it on
        return True


def wait_limits(limits=None, sleep=None, log=lambda s: None) -> None:
    """B1175: wait while the usage limits pause the run, so a merge-queue repair session starts only after the
    reset (a session started in the pause would stall, and its gate with it)."""
    import time
    limits = limits or limits_paused
    sleep = sleep or time.sleep
    said = False
    while limits() or run_paused():  # B1362a: a paused run starts no repair either
        if not said:
            log('a merge-queue repair waits for the usage limits to reset')
            said = True
        sleep(30)


def gate_dir(root: Path, n: int) -> Path:
    return Path(root) / f'gate{n}'


def ensure_worktree(repo: Path, d: Path) -> Path:
    """The kept worktree `d` (made once, detached; never removed, so its builds stay warm)."""
    if not (d / '.git').exists():
        d.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['git', 'worktree', 'add', '-q', '--detach', str(d)], cwd=str(repo),
                       capture_output=True, text=True, check=True)
    return d


@dataclass
class Result:
    entry: str
    status: str  # 'pass', 'fail', 'cancelled'
    output: str = ''
    failed: list[str] = field(default_factory=list)  # tests that failed again alone
    flakes: list[str] = field(default_factory=list)  # tests that failed, then passed alone


@dataclass
class _Gate:
    n: int
    dir: Path
    entry: str | None = None
    proc: subprocess.Popen | None = None
    cancelled: bool = False
    paused: bool = False  # B1173: stopped for the usage limits; its result is 'paused'
    thread: threading.Thread | None = None


class GatePool:
    """`gate_cmd(entry, dir)` is the shell command of an entry's gate; `failures` the regex that names failing
    tests in its output; `retest(names)` the command that reruns them alone; `prepare(entry, dir)` puts the
    entry's merge in the gate worktree; `file_flake(name, entry)` files a flake (called once per test)."""

    def __init__(self, root: Path, gate_cmd: Callable[[str, Path], str], *, size: int | None = None,
                 repo: Path | None = None, failures: str = '', retest: Callable[[list[str]], str] | None = None,
                 prepare: Callable[[str, Path], None] | None = None,
                 file_flake: Callable[[str, str], None] | None = None,
                 can_start: Callable[[], bool] = memory_ok, timeout: float | None = None,
                 trim: Callable[[Path, str, str], bool] | None = None,
                 kept: Callable[[Path], Path | None] | None = None):
        self.root, self.gate_cmd, self.repo = Path(root), gate_cmd, repo
        self.fixed_size = size  # B1258: None follows `[run] gates_max`, read again at each start
        self.size = size or gates_max()
        self.failures, self.retest, self.prepare = failures, retest, prepare
        self.file_flake, self.can_start = file_flake, can_start
        self.timeout = timeout if timeout is not None else gate_cap()  # B1173: never a gate without a cap
        self.paused: str = ''  # B1173: why the pool is paused ('' when it is not)
        self.paused_entries: list[str] = []
        self.gates = [_Gate(n, gate_dir(self.root, n)) for n in range(1, self.size + 1)]
        self.results: dict[str, Result] = {}
        self.filed: set[str] = set()
        self.lock = threading.Lock()
        self.done = threading.Condition(self.lock)
        # B1245: `trim(dir, what, why)` shrinks an idle gate worktree (slots.trim: over `[run] slot_max_gb`, or
        # whole with a why); by default the run's own when the pool has a repo (a real run), else none.
        self.trim = trim if trim is not None else (_slots_trim if repo else None)
        self.extras_done = False
        # F915: `kept(dir)` is the pass file of the exact tree in a gate worktree (<notes>/gates/<key>.pass, as
        # `merge.merge_gate` keeps them): a tree that passed once is not gated again. The run's own with a repo.
        self.kept = kept if kept is not None else (_kept_pass if repo else None)
        with _POOLS_LOCK:
            _POOLS.add(self)

    # --- start -----------------------------------------------------------------
    def running(self) -> list[str]:
        with self.lock:
            return [g.entry for g in self.gates if g.entry and g.entry != CLEANING]

    def start(self, entry: str) -> int | None:
        """Start `entry` on a free gate: its number, or None when every gate is busy or memory is short."""
        if run_paused():  # B1362a: a paused run starts no gate, and ends the running ones
            self.pause('the run is paused')
            return None
        with self.lock:
            if not self.fixed_size:  # B1258: a changed gates_max applies to a pool that is up
                self.size = gates_max()
                self.gates += [_Gate(n, gate_dir(self.root, n)) for n in range(len(self.gates) + 1, self.size + 1)]
            free = next((g for g in self.gates[:self.size] if not g.entry), None)
            if not free or self.paused:  # B1173: no gate starts while the limits pause the pool
                return None
            busy = any(g.entry for g in self.gates)
        if busy and not self.can_start():  # the first gate always runs; more only while memory allows
            return None
        with self.lock:
            if free.entry:
                return None
            free.entry, free.cancelled, free.paused, free.proc = entry, False, False, None
            self.results.pop(entry, None)
        if self.repo:
            ensure_worktree(self.repo, free.dir)
        else:
            free.dir.mkdir(parents=True, exist_ok=True)
        free.thread = threading.Thread(target=self._run, args=(free, entry), daemon=True)
        free.thread.start()
        self._watch()
        return free.n

    def _watch(self) -> None:
        """B1362a: while gates run, one thread checks each second for the run's pause and ends them on it (a
        SIGSTOP freeze can miss a gate's own process groups, which then go on compiling through the pause)."""
        with self.lock:
            if getattr(self, '_watching', False):
                return
            self._watching = True

        def loop():
            import time
            try:
                while True:
                    with self.lock:
                        busy = any(g.entry and g.entry != CLEANING for g in self.gates)
                        if not busy:
                            self._watching = False
                            return
                    if run_paused():
                        self.pause('the run is paused')
                    time.sleep(1)
            except Exception:  # noqa: BLE001 - a broken watch never breaks the pool
                with self.lock:
                    self._watching = False
        threading.Thread(target=loop, daemon=True).start()

    def _shell(self, g: _Gate, cmd: str) -> tuple[int | None, str]:
        with self.lock:
            if g.cancelled:
                return None, ''
            from .reaper import gate_argv  # B1314: what it leaves running ends with it
            argv = gate_argv(cmd)
            p = subprocess.Popen(argv or cmd, shell=not argv, cwd=str(g.dir), stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, start_new_session=True)
            g.proc = p
        _listed(p, True)  # B1115: a stop, from another process too, ends this gate (freeze.RECORD)
        try:
            from . import pause_hold  # F820: time a pause held the gate (SIGSTOP) does not count to its timeout
            out, _ = pause_hold.communicate(p, self.timeout)
        except subprocess.TimeoutExpired:
            _kill(p)
            out, _ = p.communicate()
            return None, (out or '') + '\n(gate timed out)'
        finally:
            _listed(p, False)
        return p.returncode, out or ''

    def _trim(self, g: _Gate) -> None:
        """B1245: before a gate, its worktree (claimed by this gate, so nothing runs in it) is held to the cap;
        once per pool, the gates numbered above its size are cleaned whole (nothing ever runs in them)."""
        if not self.trim:
            return
        try:
            if (g.dir / '.git').exists():
                self.trim(g.dir, f'gate {g.n}', '')
            if not self.extras_done:
                self.extras_done = True
                for d in extra_gates(self.root, self.size):
                    self.trim(d, f'gate {d.name[4:]} (above gates_max)', f'numbered above gates_max ({self.size})')
        except Exception:  # noqa: BLE001 - a failed trim never fails the gate
            pass

    def clean_idle(self, why: str) -> list[int]:
        """B1245: clean every idle gate worktree whole (the disk is low): each is claimed while cleaned, so no gate
        starts in it; a running gate is left alone. The gate numbers cleaned."""
        if not self.trim:
            return []
        with self.lock:
            idle = [g for g in self.gates if not g.entry and (g.dir / '.git').exists()]
            for g in idle:
                g.entry = CLEANING
        done = []
        try:
            for g in idle:
                try:
                    self.trim(g.dir, f'gate {g.n}', why)
                    done.append(g.n)
                except Exception:  # noqa: BLE001
                    pass
        finally:
            with self.lock:
                for g in idle:
                    g.entry = None
                self.done.notify_all()
        return done

    def _run(self, g: _Gate, entry: str) -> None:
        started = time.time()
        with self.lock:
            depth = sum(1 for x in self.gates if x.entry and x.entry != CLEANING)
        self._trim(g)
        try:
            if self.prepare:
                self.prepare(entry, g.dir)
            mark = self._kept(g.dir)
            if mark is not None and mark.exists():
                res = Result(entry, 'pass', 'the gate already passed on this exact tree; not run again')
            else:
                cmd = self.gate_cmd(entry, g.dir)
                rc, out = self._shell(g, cmd)
                res = self._judge(g, entry, rc, out, cmd)
                if mark is not None and res.status == 'pass' and not g.cancelled and not g.paused:
                    try:
                        mark.parent.mkdir(parents=True, exist_ok=True)
                        mark.write_text(entry + '\n', encoding='utf-8')
                    except OSError:
                        pass
        except Exception as e:  # noqa: BLE001 - a broken gate fails its entry, never the pool
            res = Result(entry, 'fail', f'the gate could not run: {e}')
        with self.lock:
            if g.paused:
                res = Result(entry, 'paused', res.output)
            elif g.cancelled:
                res = Result(entry, 'cancelled', res.output)
        self._record(g, entry, started, depth, res)  # B1365: written before result() can return
        with self.lock:
            self.results[entry] = res
            g.entry, g.proc = None, None
            self.done.notify_all()

    def _record_path(self) -> Path:
        """F926: the gate record: <repo>/.runner/gates.jsonl for a run's pool, else <root>/gates.jsonl."""
        return (Path(self.repo) / '.runner' if self.repo else self.root) / RECORD_NAME

    def _record(self, g: _Gate, entry: str, started: float, depth: int, res: Result) -> None:
        """F926: one JSON line per gate that ended; a failed write never fails the gate."""
        try:
            rec = gate_record(entry, g.n, started, time.time(), depth, res)
            p = self._record_path()
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec) + '\n')
        except Exception:  # noqa: BLE001
            pass

    def _kept(self, d: Path) -> Path | None:
        """F915: the pass file of the tree in `d`, or None (no cache, or its key could not be read)."""
        if not self.kept:
            return None
        try:
            return self.kept(d)
        except Exception:  # noqa: BLE001 - no key: the gate runs
            return None

    def _judge(self, g: _Gate, entry: str, rc, out: str, cmd: str | None = None) -> Result:
        if rc == 0:
            return Result(entry, 'pass', out)
        if g.cancelled:
            return Result(entry, 'cancelled', out)
        names = sorted(set(n for n in re.findall(self.failures, out, re.M) if n)) if self.failures else []
        if not names and cmd and rc in (-9, 137):  # SIGKILL, bare or through the reaper's shell
            # F904: the gate itself was killed (a low-memory kill), no suite named: run it once more before blaming
            rrc, rout = self._shell(g, cmd)
            if g.cancelled:
                return Result(entry, 'cancelled', out)
            out += f'\n--- gate killed (SIGKILL); run once more ---\n{rout}'
            names = sorted(set(n for n in re.findall(self.failures, rout, re.M) if n)) if self.failures else []
            return Result(entry, 'pass' if rrc == 0 else 'fail', out, failed=[] if rrc == 0 else names)
        if not names or not self.retest:
            return Result(entry, 'fail', out, failed=names)
        failed, flakes = [], []
        for n in names:  # each alone, so another test's load is not in it
            rrc, rout = self._shell(g, self.retest([n]))
            if g.cancelled:
                return Result(entry, 'cancelled', out)
            out += f'\n--- rerun alone: {n} ---\n{rout}'
            (flakes if rrc == 0 else failed).append(n)
        for n in flakes:
            self._file(n, entry)
        if not failed and cmd:
            # F904: the gate stops at its first failing suite (F889), so the suites after it never ran: with every
            # failure passing alone, the gate runs once more; only what fails then counts against the entry
            rrc, rout = self._shell(g, cmd)
            if g.cancelled:
                return Result(entry, 'cancelled', out)
            out += f'\n--- every failure passed alone; the gate once more ---\n{rout}'
            if rrc != 0:  # a suite that already passed alone flaking again does not count; a new one, or none named, does
                again = sorted(set(n for n in re.findall(self.failures, rout, re.M) if n))
                failed = [n for n in again if n not in flakes] if again else names
        return Result(entry, 'fail' if failed else 'pass', out, failed=failed, flakes=flakes)

    def _file(self, name: str, entry: str) -> None:
        with self.lock:
            if name in self.filed:
                return
            self.filed.add(name)
        (self.file_flake or _file_flake)(name, entry)

    # --- cancel and collect ----------------------------------------------------
    def pause(self, why: str) -> list[str]:
        """B1173: the usage limits pause the run: stop every running gate (each ends 'paused', its merge stays
        built in its gate worktree) and start none until `resume`. The entries it stopped."""
        with self.lock:
            self.paused = why or 'paused for limits'
            hit = [g for g in self.gates if g.entry and not g.cancelled]
            for g in hit:
                g.paused = g.cancelled = True
            procs = [g.proc for g in hit if g.proc]
            got = [g.entry for g in hit]
            self.paused_entries += [e for e in got if e not in self.paused_entries]
        for p in procs:
            _kill(p)
            if os.name != 'nt':  # B1365: no process groups or SIGCONT on Windows
                try:  # B1362a: a gate the pause froze (SIGSTOP) takes the SIGTERM only once continued
                    os.killpg(p.pid, signal.SIGCONT)
                except (ProcessLookupError, PermissionError, OSError, AttributeError):
                    pass
        return got

    def resume(self) -> list[str]:
        """B1173: the limits lifted: gates may start again. The entries `pause` stopped, each given back once."""
        with self.lock:
            self.paused = ''
            out, self.paused_entries = self.paused_entries, []
            return out

    def cancel(self, entry: str) -> bool:
        """Stop `entry`'s gate (an entry ahead of it failed); its result is 'cancelled'."""
        with self.lock:
            g = next((g for g in self.gates if g.entry == entry), None)
            if not g:
                return False
            g.cancelled = True
            p = g.proc
        if p:
            _kill(p)
        return True

    def result(self, entry: str, timeout: float | None = None) -> Result | None:
        """`entry`'s result, waiting up to `timeout` for it (None: not ended yet)."""
        with self.done:
            self.done.wait_for(lambda: entry in self.results, timeout)
            return self.results.get(entry)

    def collect(self) -> list[Result]:
        """The results that ended since the last collect."""
        with self.lock:
            out = list(self.results.values())
            self.results.clear()
            return out


RECORD_NAME = 'gates.jsonl'  # F926: the gate record, one JSON line per gate
SUITE_RAN = re.compile(r'^== (tests/\S+\.py)', re.M)  # the test gate's line before each suite
SUITE_FAILED = re.compile(r'FAILED or timed out: (tests/\S+\.py)')


def gate_record(entry: str, n: int, started: float, ended: float, depth: int, res: Result) -> dict:
    """F926: the record of one gate: its entry, gate number, start and end (epoch s), minutes, stack depth (the
    gates running when it started, itself counted), result, suites run, first failing suite, and `no_tests` for a
    gate that failed before any suite ran (its merge or prepare broke, or it was killed at once)."""
    out = res.output or ''
    ran = list(dict.fromkeys(SUITE_RAN.findall(out)))
    first = SUITE_FAILED.search(out)
    first_failed = first.group(1) if first else (res.failed[0] if res.failed else '')
    return {'entry': entry, 'gate': n, 'host': socket.gethostname(), 'start': round(started, 1),
            'end': round(ended, 1), 'minutes': round((ended - started) / 60, 2), 'depth': depth,
            'result': res.status, 'suites': ran, 'first_failed': first_failed,
            'no_tests': res.status == 'fail' and not ran}


CLEANING = '\0cleaning'  # B1245: the entry of a gate held while its worktree is cleaned
_POOLS: 'weakref.WeakSet[GatePool]' = weakref.WeakSet()
_POOLS_LOCK = threading.Lock()


def _kept_pass(d: Path) -> Path | None:
    """F915: the run's kept pass of the tree in `d`, under the key `merge.merge_gate` uses."""
    from . import merge, state
    if state.C is None:  # no loaded Config (a test, a bare import): no cache
        return None
    return state.C.notes(merge.GATES) / f'{merge.gate_key(d)}.pass'


def _slots_trim(d: Path, what: str, why: str = '') -> bool:
    from . import slots
    return slots.trim(d, what, why)


def extra_gates(root: Path, size: int) -> list[Path]:
    """B1245: the gate worktrees under `root` numbered above `size` (left from a larger gates_max)."""
    root = Path(root)
    if not root.is_dir():
        return []
    return sorted((d for d in root.iterdir() if re.fullmatch(r'gate\d+', d.name) and int(d.name[4:]) > size
                   and (d / '.git').exists()), key=lambda d: int(d.name[4:]))


def clean_gates(root: Path, why: str, trim: Callable[[Path, str, str], bool] | None = None) -> list[str]:
    """B1245: the low-disk clean of the gate worktrees under `root`: the idle gates of the live pools there, and
    every gate no live pool can run in (above its size, or with no pool at all). A running gate is left alone."""
    root = Path(root)
    with _POOLS_LOCK:
        pools = [p for p in _POOLS if p.root == root]
    out, owned = [], set()
    for p in pools:
        owned |= {g.n for g in p.gates}
        out += [f'gate{n}' for n in p.clean_idle(why)]
    trim = trim or _slots_trim
    if root.is_dir():
        for d in sorted(root.iterdir()):
            if re.fullmatch(r'gate\d+', d.name) and int(d.name[4:]) not in owned and (d / '.git').exists():
                try:
                    trim(d, f'gate {d.name[4:]}', why)
                    out.append(d.name)
                except Exception:  # noqa: BLE001
                    pass
    return out


def _listed(p: subprocess.Popen, on: bool) -> None:
    """B1115: list a gate's process with the run's others (freeze.PROCS, written to freeze.RECORD), or take it off:
    `stop` ends what is listed there, and a pool gate is in a session of its own that a stop would miss."""
    from . import freeze
    with freeze.CV:
        if on:
            freeze.PROCS[p.pid] = p
        else:
            freeze.PROCS.pop(p.pid, None)
        freeze._record()


def _kill(p: subprocess.Popen) -> None:
    try:
        if os.name == 'posix':
            os.killpg(p.pid, signal.SIGTERM)
        else:
            p.terminate()
    except (ProcessLookupError, PermissionError, OSError):
        pass


def _file_flake(name: str, entry: str) -> None:
    """Hand the flake to the run's flake list (`land.file_flaky` files it as a task)."""
    try:
        from . import land
        land.flaky(entry, [name])
    except Exception:  # noqa: BLE001
        pass
