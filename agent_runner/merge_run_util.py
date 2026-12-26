"""C112: the small helpers of the merge queue (merge_run): whether it is on, restart hold, test-run cap, bump check.
merge_run re-exports them, so callers and tests keep using `merge_run.NAME`."""
from __future__ import annotations

import subprocess
import time

RESTART_WAIT = 30 * 60  # s: default for [run] restart_wait


def _git(d, *a) -> subprocess.CompletedProcess:
    return subprocess.run(['git', *a], cwd=str(d), capture_output=True, text=True)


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
