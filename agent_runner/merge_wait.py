"""B1088: what a release's fix ahead of the merge lock must not wait for: a task whose merge itself waits for a
release (`merge.hold_for_release`). Each would wait for the other for ever (V81 and C94, 2026-12-10)."""

from __future__ import annotations

from contextlib import contextmanager

from agent_runner import plan as P

ON_RELEASE: set[str] = set()  # tasks whose merge waits in `merge.hold_for_release` (under merge.FIX_DIRS_LOCK)


def fixing_ahead_of(tid: str, files: set[str], fixing: dict[str, set[str]]) -> list[str]:
    """The tasks fixed ahead in `files` (`fixing`: merge.FIXING) that `tid`'s fix waits for. A release never
    waits for one whose merge waits for a release."""
    return sorted(t for t, fs in fixing.items() if t != tid and fs & files
                  and not (P.release(tid) and t in ON_RELEASE))


@contextmanager
def on_release(tid: str, lock):
    """`tid`'s merge waits for a release meanwhile: a release's fix waiting on it (on `lock`) is woken."""
    with lock:
        ON_RELEASE.add(tid)
        lock.notify_all()
    try:
        yield
    finally:
        with lock:
            ON_RELEASE.discard(tid)
