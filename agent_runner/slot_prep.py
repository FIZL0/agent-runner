"""F500: slot worktrees built faster. A new worktree is registered under one lock and checked out outside it, so
several are built at once; a slot past the run's count is kept as a spare (`.spare-sN`) and moved back into
use instead of being built again; each step's time is logged, so the slow one shows."""

from __future__ import annotations

import threading
import time
from pathlib import Path

from agent_runner import state as S  # S.X: init and runner.X = v reach it

REGISTER = threading.Lock()  # `git worktree prune/add/move` change .git/worktrees: one at a time
_DIR_LOCKS: dict[str, threading.Lock] = {}
_DIR_LOCKS_LOCK = threading.Lock()
SLOW = 5.0  # a step slower than this many seconds is logged


def dir_lock(d: Path) -> threading.Lock:
    """One lock per worktree folder: a slot being prepared is not built twice at once."""
    with _DIR_LOCKS_LOCK:
        return _DIR_LOCKS.setdefault(str(d), threading.Lock())


def timed(what: str, step: str, t0: float, always: bool = False) -> None:
    if (s := time.monotonic() - t0) >= SLOW or always:
        S.log(f'{what}: {step} took {s:.0f}s')


def spares() -> list[Path]:
    return sorted(d for d in S.SLOTS_DIR.glob('.spare-*') if d.is_dir())


def keep_spare(d: Path) -> bool:
    """Move the unused slot worktree `d` aside as a spare, still registered with git, for a later slot."""
    with REGISTER:
        target = S.SLOTS_DIR / f'.spare-{d.name}-{int(time.time())}'
        return S.git('worktree', 'move', str(d), str(target)).returncode == 0


def build(d: Path, branch: str) -> None:
    """Make `d` a worktree on `branch` (detached): a spare moved in when there is one, else a new one whose
    checkout runs outside the registration lock."""
    what = f'worktree {d.name}'
    t0 = time.monotonic()
    with REGISTER:
        S.SLOTS_DIR.mkdir(parents=True, exist_ok=True)
        S.git('worktree', 'prune')
        for s in spares():
            if S.git('worktree', 'move', str(s), str(d)).returncode == 0:
                break
        else:
            s = None
            from agent_runner.config import long_paths
            long_paths(S.ROOT)
            if S.git('worktree', 'add', '-q', '--no-checkout', '--detach', str(d), branch).returncode:
                S.log(f'{what}: git worktree add failed')
                return
    if s is not None:
        if S.git('checkout', '-q', '-f', '--detach', branch, cwd=d).returncode:
            S.log(f'{what}: the spare {s.name} could not check out {branch}')
        timed(what, f'reusing the spare {s.name}', t0, always=True)
        return
    t1 = time.monotonic()
    S.git('checkout', '-q', '-f', cwd=d)
    timed(what, 'the checkout', t1)
    timed(what, 'building it', t0, always=True)


def ensure(d: Path, branch: str, own) -> float:
    """`d` built if `own(d)` says it is not a worktree of this repo, under its folder's lock; the time after."""
    with dir_lock(d):  # a slot prepared in the background is not built twice
        if not own(d):
            build(d, branch)
    return time.monotonic()


def trust(d: Path, agent, t0: float) -> None:
    """The agent's trust of `d` (one shared settings file, so one at a time), and the time since `t0` logged."""
    with REGISTER:
        agent.trust(d)
        if S.ROOT:  # B1217: Claude Code asks "Trust this repository? <main checkout>, opened from <worktree>"
            agent.trust(Path(S.ROOT))
    timed(f'worktree {d.name}', 'its copies, links and trust', t0)


def prepare(ns: list[int], branch: str, worktree) -> list[threading.Thread]:
    """Build the missing slot worktrees of `ns` at once, in the background, instead of one per slot start."""
    out = []
    for n in ns:
        if not (S.SLOTS_DIR / f's{n}').exists():
            t = threading.Thread(target=_prepare_one, args=(n, branch, worktree), daemon=True)
            t.start()
            out.append(t)
    return out


def _prepare_one(n: int, branch: str, worktree) -> None:
    try:
        worktree(n, branch)
    except Exception as e:  # the slot's own start builds it again and reports
        S.log(f'slot {n}: preparing its worktree failed: {e}')


def sparse_dirs(files, always=()) -> list[str]:
    """F548: the folders a sparse slot checks out: each `files:` path's folder (a pattern's part before its
    first wildcard), plus `always`. A file at the top gives no folder: cone mode keeps the top's files."""
    out = set()
    for p in [*files, *(f'{a.rstrip("/")}/' for a in always)]:
        p = p.split('*', 1)[0].replace('\\', '/')
        folder = p[:p.rfind('/')] if '/' in p else ''
        if folder.strip('/'):
            out.add(folder.strip('/'))
    return sorted(out)


def sparse(d: Path, files) -> bool:
    """F548: with `[run] sparse`, slot worktree `d` checks out only the task's folders (`sparse_dirs`);
    without it, a worktree left sparse by an earlier run is made whole again. True when it changed anything."""
    run = S.C.run
    on = S.git('config', '--get', 'core.sparseCheckout', cwd=d).stdout.strip() == 'true'
    if not run.get('sparse') or not files:  # a task naming no files gets the whole tree
        return on and S.git('sparse-checkout', 'disable', cwd=d).returncode == 0
    dirs = sparse_dirs(files, run.get('sparse_always') or ())
    r = S.git('sparse-checkout', 'set', '--cone', *dirs, cwd=d)
    if r.returncode:
        S.log(f'worktree {d.name}: sparse checkout failed: {r.stderr.strip()[:200]}')
    return r.returncode == 0


def ready(d: Path, task, what: str, step: str, t0: float) -> None:
    """A slot's worktree for `task` made sparse when the setting says so (F548), and the time it took logged."""
    sparse(d, task[2] if len(task) > 2 else ())
    timed(what, step, t0)


def at_head(d: Path, paths) -> list[str]:
    """B999c: each of `paths` (relative to worktree `d`) whose content differs from HEAD's put back to HEAD's,
    compared by content, not by git's stat cache (a copy written in the same second can pass for current);
    the paths it restored, logged. A path not in HEAD is left alone."""
    out = []
    for p in paths:
        want = S.git('rev-parse', '-q', '--verify', f'HEAD:{p}', cwd=d).stdout.strip()
        f = d / p
        if not want or not f.is_file():
            continue
        if S.git('hash-object', '--', p, cwd=d).stdout.strip() == want:
            continue
        old = f.read_bytes()
        f.unlink()  # gone, so the checkout writes it whatever the index's stat says
        if S.git('checkout', '-q', 'HEAD', '--', p, cwd=d).returncode == 0:
            out.append(p)
        else:  # never left without the file
            f.write_bytes(old)
            S.log(f'worktree {d.name}: {p} differs from its HEAD and could not be checked out again')
    if out:
        S.log(f'worktree {d.name}: {", ".join(out)} differed from its HEAD after the checkout; put back')
    return out


def task_checkout(d: Path, name: str, base: str):
    """B999c: `git checkout -B name base` in slot worktree `d`, then its plan files made HEAD's (`at_head`)."""
    import os
    base = lane_base(name, base)
    co = S.git('checkout', '-q', '-B', name, base, cwd=d)
    if not co.returncode and not S.C.plan_external:  # an external plan is not in the worktree
        at_head(d, [os.path.relpath(p, S.C.root).replace(os.sep, '/') for p in (S.C.todo, S.C.plan_dir / 'DONE.md')])
    return co


def lane_base(name: str, base: str) -> str:
    """F732a: the start of task branch `name` (task/ID): its lane's branch (lane/NAME, made from `base` when
    missing) when `base` is a branch whose plan has the task targeting a lane; else `base` as is (a commit, an
    asked/ or waiting/ branch, a lane already, or a task for the main branch)."""
    from agent_runner import branch_queue as lanes, plan as P
    tid = name.removeprefix('task/')
    if name == tid or lanes.name_of(base) or base.startswith(('asked/', 'waiting/', 'task/', 'wip/')) or \
            S.git('show-ref', '-q', '--verify', 'refs/heads/' + base).returncode:
        return base
    try:
        ls = S.plan_text(base)
        lane = lanes.branch_of(next((ls[i] for _, _, t, _, i in P.iter_tasks(ls) if t == tid), ''))
        if not lane:
            return base
        b = lanes.create(S.ROOT, lane, base)
    except Exception as e:  # noqa: BLE001 - a plan or git hiccup starts it on base, as before lanes
        S.log(f'{tid}: its lane branch could not be read or made ({e}); it starts on {base}')
        return base
    S.log(f'{tid}: starts on branch {b}')
    return b
