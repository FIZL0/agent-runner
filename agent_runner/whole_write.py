"""B807: a file written whole, and one change of it at a time, whatever process or thread writes it."""
from __future__ import annotations

import functools
import os
import time
import uuid
from pathlib import Path

from agent_runner import plat

LOCK_WAIT = 10.0  # s a change waits for the one before it; those take milliseconds


def write_whole(path: Path, data: bytes, mode: int | None = None) -> None:
    """Put `data` at `path` by way of a temp file of this call's own beside it, removed when that fails: two writers
    never share one, and a reader never sees half a file. `mode`: the file's permission bits."""
    tmp = path.with_name(f'{path.name}.{uuid.uuid4().hex}.tmp')
    try:
        tmp.write_bytes(data)
        if mode is not None:
            os.chmod(tmp, mode)
        replace_retrying(tmp, path)
    except BaseException:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass  # what failed first is the error to show
        raise


REPLACE_WAIT = 2.0  # s a replace keeps trying while another process holds the file open (B930)


def replace_retrying(tmp: Path, path: Path, retry: bool | None = None, replace=None, wait=REPLACE_WAIT) -> None:
    """os.replace; on Windows (or `retry`) a PermissionError is tried again for `wait` seconds, as a process that
    reads the file holds it open without FILE_SHARE_DELETE for a moment. The last error is raised."""
    replace = replace or os.replace
    retry = plat.WINDOWS if retry is None else retry
    end = time.monotonic() + wait
    pause = 0.01
    while True:
        try:
            replace(tmp, path)
            return
        except PermissionError:
            if not retry or time.monotonic() >= end:
                raise
            time.sleep(pause)
            pause = min(pause * 2, 0.2)


def _hold(lock: Path):
    """The open lock file; None when it cannot be had (a folder not writable, or held past LOCK_WAIT): the change
    is then made without it, as a person's command must not fail over the lock."""
    end = time.monotonic() + LOCK_WAIT
    try:
        lock.parent.mkdir(parents=True, exist_ok=True)
        while not (f := plat.lock(lock)):
            if time.monotonic() >= end:
                return None
            time.sleep(0.02)
    except OSError:
        return None
    return f


def one_change(lock_file):
    """A function that reads a file, changes it and writes it, run under the lock `lock_file()` names. Not
    re-entrant: one such function must not call another with the same lock."""
    def wrap(change):
        @functools.wraps(change)
        def locked(*args, **kw):
            f = _hold(lock_file())
            try:
                return change(*args, **kw)
            finally:
                if f:
                    f.close()
        return locked
    return wrap
