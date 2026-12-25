"""Sweeping the temp folders of ended sessions and ending what they left running (split out of watch.py, C94)."""

from __future__ import annotations

import os
import re
import shutil
import signal
import time
from pathlib import Path

from agent_runner import plat
from agent_runner.slots import sids, tmp_roots
from agent_runner.state import C, log, queued, SLOTS_DIR
from agent_runner.watch_stop import full_mark


SESSION_TMP_KEEP = 24 * 3600  # s with no file written before a session's temp folder that nothing runs is swept
SWEEP_EVERY = 6 * 3600        # s between sweeps in a long run
_swept = [-1e9]


def drop_session_tmp(sid: str) -> None:
    """Delete session `sid`'s temp folder and long brief: it has ended for good (not queued to resume)."""
    if not re.fullmatch(r'[0-9a-f-]{36}', sid or ''):
        return
    C.notes(f'{sid}.brief').unlink(missing_ok=True)
    full_mark(sid, C).unlink(missing_ok=True)
    for root in tmp_roots():
        for d in root.glob(f'claude-*/*/{sid}'):
            shutil.rmtree(d, ignore_errors=True)


def project_slug(p: Path) -> str:
    """Claude Code's folder name for a working directory: every character but [A-Za-z0-9] as '-'."""
    return re.sub(r'[^A-Za-z0-9]', '-', str(p.resolve()))


def live_sessions() -> set[str]:
    """The session ids of every agent process running now (POSIX; empty where /proc is missing)."""
    out = set()
    for f in Path('/proc').glob('[0-9]*/cmdline'):
        try:
            args = f.read_text(errors='replace').split('\0')
        except OSError:
            continue
        out.update(sids(args))
    return out


def end_orphans() -> None:
    """End what ended sessions left running (POSIX). Killing a session leaves its tools' processes behind,
    reparented to init: partyboard collected Gradle daemons and `find /` crawls of an sftp mount that ran
    for 20 h, 5 GB and two cores between them. Each carries AGENT_RUNNER=1 and its session's
    CLAUDE_CODE_SESSION_ID in its environment (a detached daemon too); one whose session no agent runs
    any more gets SIGTERM, then SIGKILL."""
    if plat.WINDOWS:
        return
    live, found = live_sessions(), []
    for f in Path('/proc').glob('[0-9]*/environ'):
        try:
            env = dict(v.split('=', 1) for v in f.read_bytes().decode(errors='replace').split('\0') if '=' in v)
        except OSError:
            continue
        pid = int(f.parent.name)
        if env.get('AGENT_RUNNER') == '1' and (s := env.get('CLAUDE_CODE_SESSION_ID')) and s not in live \
                and pid != os.getpid():
            found.append((pid, s, ' '.join(plat.cmdline(pid) or [])[:80]))
    if found:  # a session whose agent started after the first read is live: read again before ending any
        live = live_sessions()
        found = [f for f in found if f[1] not in live]
    for pid, s, what in found:
        log(f'ending pid {pid} left by session {s}: {what}')
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    end = time.monotonic() + 5
    while (found := [f for f in found if plat.alive(f[0])]) and time.monotonic() < end:
        time.sleep(0.25)
    for pid, *_ in found:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


def newest_write(d: Path) -> float:
    newest = d.stat().st_mtime
    for top, dirs, files in os.walk(d):
        for name in dirs + files:
            try:
                newest = max(newest, os.lstat(os.path.join(top, name)).st_mtime)
            except OSError:
                pass
    return newest


def sweep_tmp(force: bool = False) -> None:
    """Delete this repository's sessions' temp folders (the slots' and the merge worktree's) that no process
    runs, no resume waits for, and nothing wrote to in SESSION_TMP_KEEP: a session that ended while no run
    was up or under a Ctrl-C'd run. Not the main checkout's: a person's interactive session
    there has no session id on its command line to tell it is still running."""
    if not force and time.monotonic() - _swept[0] < SWEEP_EVERY:
        return
    _swept[0] = time.monotonic()
    if plat.WINDOWS:  # no /proc to tell a live session from a finished one
        return
    end_orphans()
    keep = live_sessions() | {q[1] for q in queued().values()}
    mine = {project_slug(d) for d in SLOTS_DIR.glob('*') if re.fullmatch(r's\d+|merge|fix\d+', d.name)}
    cutoff, freed = time.time() - SESSION_TMP_KEEP, 0
    for root in tmp_roots():
        for proj in root.glob('claude-*/*'):
            if proj.name not in mine:
                continue
            for d in proj.iterdir():
                if not re.fullmatch(r'[0-9a-f-]{36}', d.name) or d.name in keep or not d.is_dir():
                    continue
                try:
                    if newest_write(d) > cutoff:
                        continue
                    freed += sum(f.stat().st_size for f in d.rglob('*') if f.is_file() and not f.is_symlink())
                except OSError:
                    continue
                shutil.rmtree(d, ignore_errors=True)
    if freed:
        log(f'swept {freed / 2**20:,.0f} MB of ended sessions\' temp folders')

