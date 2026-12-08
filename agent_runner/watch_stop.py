"""The idle Stop hook: ends a finished session that sat idle (split from watch.py, C85)."""

from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import shutil
import signal
import socket
import subprocess as sp
import sys
import threading
import time
from pathlib import Path

from agent_runner import plan_concepts
from agent_runner import claude_use, cost, gitops, plat, shared_tools
from agent_runner.config import finished_mark, runner_cmd
from agent_runner.tools import ended
from agent_runner.state import (banner, C, FORCED, forced, git, log, PAUSED, POWER, queued, READING,
    SLOTS_DIR, stopped_by, stopping)
from agent_runner.sched import open_tasks
from agent_runner.slots import entries, GB, marker_pid, MUX, sids, slot_env, SLOTS, tmp_roots, transcript
from agent_runner.slots import claude_drift, remote_off_why



DONE_IDLE = 5  # s a session whose `done` succeeded stays at its prompt: the next task starts that much sooner


def stop_hook(idle: int) -> int:
    """Stop hook for a session this runner started: end it once it has been idle for `idle` seconds.

    A finished agent otherwise sits at its prompt forever, and the loop never starts the next task. "Idle"
    means no new user or tool-result entry in the transcript, so typing into the pane keeps the session
    alive: you can take one over by hand. A session with a background task running gets a much longer
    grace (`AGENT_RUNNER_IDLE_BG`, 1800 s), because a background task normally ends and wakes it. Past the
    grace the waiter still leaves alone a session whose agent has a child process (its background command:
    a `done` queued behind other test runs can take longer than any grace), up to
    `AGENT_RUNNER_IDLE_MAX` (10800 s) after the stop.

    A usage limit is deliberately *not* idleness: Claude Code prints "continuing automatically at <reset>"
    and resumes by itself, so the waiter leaves such a session alone.
    """
    if not os.environ.get('AGENT_RUNNER'):
        return 0  # a hook file in a checkout also fires for a person's own session there: never end that one
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return 0
    t = ev.get('transcript_path') or ev.get('transcriptPath')
    if not t or not os.path.exists(t):
        return 0
    if ev.get('hook_event_name', 'Stop') == 'Stop' and (said := full_message(t)):  # F177: the turn goes on with it
        print(json.dumps({'decision': 'block', 'reason': said}))
        return 0
    if idle < 0:  # a stream session: `run_stream` ends it
        return 0
    if ended():  # F102: the agent ran `finish` or `ask`: end it now
        idle = 0
    elif finished():  # `done` succeeded: nothing left to wait for, and its leftovers get no grace
        idle = min(idle, DONE_IDLE)
    elif ev.get('background_tasks'):
        idle = max(idle, int(os.environ.get('AGENT_RUNNER_IDLE_BG', 1800)))
    # POSIX: the hook's parent is the agent. Windows: the hook runs under Git Bash, whose pid is not the
    # agent's, so the pid comes from the marker the slot's shim keeps (run_session)
    pid = os.getppid()
    if plat.WINDOWS and (m := os.environ.get('AGENT_RUNNER_MARKER')):
        pid = marker_pid(Path(m)) or pid
    try:
        plat.spawn_detached([*runner_cmd(), 'run', '--stop-waiter', str(pid), t, str(_user_entries(t)), str(idle)])
    except Exception:
        pass
    return 0


def context_peak(t: str) -> int:
    """The biggest context, in tokens, of transcript file `t`'s own calls (as `usage` counts it); 0 unread. For
    the Stop hook, which runs with no run's config loaded."""
    peak = 0
    try:
        with open(t, encoding='utf-8', errors='replace') as f:
            for l in f:
                if '"usage"' not in l:
                    continue
                try:
                    d = json.loads(l)
                    u = d['message']['usage'] if d['type'] == 'assistant' and not d.get('isSidechain') else {}
                    peak = max(peak, sum(u.get(k) or 0 for k in ('input_tokens', 'cache_read_input_tokens',
                                                                  'cache_creation_input_tokens')))
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
    except OSError:
        pass
    return peak


def full_mark(sid: str, c) -> Path:
    """Left when session `sid` was told its context is full (F177): it is told once, resumed or not."""
    return c.notes(f'{sid}.full')


def full_message(t: str) -> str:
    """F177: what a slot's task session is told once, as a turn of its ends with its context past `[run]
    context_warn`; '' otherwise: not past it, told before, `done` or `finish` ran, no task, or any trouble."""
    if not os.environ.get('AGENT_RUNNER_SLOT') or finished():
        return ''
    try:
        from agent_runner import plan as P
        from agent_runner.brief import CONTEXT_FULL
        from agent_runner.config import cfg
        from agent_runner.tools import task_here
        c = cfg()
        warn = int(c.run.get('context_warn') or 0)
        mark = full_mark(Path(t).stem, c)
        if warn <= 0 or mark.exists() or (peak := context_peak(t) // 1000) <= warn or not (tid := task_here()) \
                or plan_concepts.concept(tid) or P.release(tid):  # neither is split into parts
            return ''
        mark.write_text(f'{peak}\n', encoding='utf-8')  # before it is said: a mark that cannot be left says nothing
        return CONTEXT_FULL.format(tid=tid, peak=peak, warn=warn, runner=c.command)
    except (Exception, SystemExit):  # noqa: BLE001 - a warning never breaks the hook that ends sessions
        return ''


# a user message or a tool result
USER_ENTRY = re.compile(r'"type":"user"')


def _user_entries(t: str) -> int:
    try:
        with open(t, encoding='utf-8', errors='replace') as f:
            return sum(1 for l in f if USER_ENTRY.search(l))
    except OSError:
        return -1


WAITER_POLL = 60  # s between looks at a session whose background command is still running


def finished() -> bool:
    """This slot's `done` has succeeded (`finished_mark`), or its agent ran `finish` or `ask` (F102)."""
    return bool((m := finished_mark()) and m.exists()) or ended()


def _wait_on(pid: int, seconds: float) -> bool:
    """Sleep up to `seconds`, looking every WAITER_POLL s whether `pid` still runs. False (at once) once it
    is gone: a waiter for an ended session has nothing left to do, and must not linger for hours (B55)."""
    end = time.time() + seconds
    while plat.alive(pid):
        left = end - time.time()
        if left <= 0:
            return True
        time.sleep(min(left, WAITER_POLL))
    return False


def stop_waiter(pid: int, t: str, n: int, idle: int) -> int:
    until = time.time() + max(idle, int(os.environ.get('AGENT_RUNNER_IDLE_MAX', 10800)))
    if not _wait_on(pid, idle):
        return 0  # the session ended by itself during the grace
    while True:
        if not plat.alive(pid):
            return 0
        if _user_entries(t) != n:
            return 0  # the human typed, or a tool came back: the session is alive, leave it
        try:
            text = open(t, encoding='utf-8', errors='replace').read()
        except OSError:
            text = ''
        tail = text[text.rfind('continuing automatically'):] if 'continuing automatically' in text else ''
        if tail and '"tool_use"' not in tail:
            return 0  # waiting out a usage limit; Claude Code resumes it at the reset
        # a child is a command the agent still runs (a `done` that waited 30 min for a test slot was killed
        # with its session, and the work it was about to commit went with it): it ends and wakes the agent.
        # Once `done` has succeeded there is nothing left to protect: a leftover background command (a wait
        # loop that never ends) must not hold the slot for hours
        if not plat.children(pid) or time.time() >= until or finished():
            break
        if not _wait_on(pid, WAITER_POLL):
            return 0
    plat.terminate(pid)
    return 0
