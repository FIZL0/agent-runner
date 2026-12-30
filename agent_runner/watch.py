"""Watching sessions: transcripts, stalls, cut-offs and resumes, temp folders, memory, the API and
usage caps, upgrades, and the idle Stop hook."""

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


def state_line() -> str:
    """What the keys have set, for `?` and after each key."""
    what = [f'{SLOTS} slot{"s" if SLOTS != 1 else ""}']
    if stopping():
        what.append('stopping now (s!)' if forced() else f'stopping ({stopped_by()})')
    if PAUSED[0]:
        what.append('paused')
    if FORCED[0]:
        what.append('usage caps off (f)')
    if LATEST_SAID[0]:
        what.append(f'agent-runner {LATEST_SAID[0]} is out (u upgrades)')
    if POWER:
        what.append(f'{POWER} when ' + ('it stops' if stopping() else 'idle'))
    return ', '.join(what)


def stats(sid: str) -> str:
    """'N min, N calls, context Nk first, Nk peak' for the exit line. Watch the peak over a run: if it keeps
    creeping up, or more tasks come back blocked, the tasks are too big."""
    calls, ctx, ts = usage(sid)
    if not ctx or not ts:
        return 'no transcript'
    span = (dt.datetime.fromisoformat(ts[-1].replace('Z', '+00:00')) -
            dt.datetime.fromisoformat(ts[0].replace('Z', '+00:00')))
    return f'{int(span.total_seconds()) // 60} min, {calls} calls, context {ctx[0] // 1000}k first, {max(ctx) // 1000}k peak'


def context_over(sid: str, warn_k) -> tuple[str, dict] | None:
    """F25: when session `sid`'s context peaked past `warn_k` k tokens ([run] context_warn; 0 is off), what
    its exit line adds, 'peaked 168k (over 150k): runner.py 61k, test_runner.py 22k', and the event's fields
    (peak, warn, top); else None. Soft only: the fix is a smaller task or a split file."""
    try:
        warn = int(warn_k or 0)
    except (TypeError, ValueError):
        return None
    ctx = usage(sid)[1]
    if warn <= 0 or not ctx or (peak := max(ctx) // 1000) <= warn:
        return None
    t = transcript(sid)
    top = ', '.join(f'{k} {v}k' for k, v in (cost.filled(t) if t else []))
    return f'peaked {peak}k (over {warn}k)' + (f': {top}' if top else ''), {'peak': peak, 'warn': warn, 'top': top}


def usage(sid: str) -> tuple[int, list[int], list[str]]:
    """Session `sid`'s assistant calls, the context of each (input tokens, cache reads and writes too), and
    its entries' timestamps."""
    calls, ctx, ts = 0, [], []
    for d in entries(sid):
        if not isinstance(d, dict):
            continue
        ts += [d['timestamp']] if 'timestamp' in d else []
        if d.get('type') == 'assistant' and (u := d.get('message', {}).get('usage')):
            calls += 1
            ctx.append(sum(u.get(k, 0) for k in ('input_tokens', 'cache_read_input_tokens',
                                                 'cache_creation_input_tokens')))
    return calls, ctx, ts


_busy_at: dict[str, float] = {}  # session id → when stalled() last saw it running a tool


_cpu_seen: dict[str, float] = {}  # session id → its process tree's CPU seconds at stalled()'s last look


def tree_cpu(pid: int) -> float | None:
    """CPU seconds `pid` and its descendants used so far (Linux /proc), or None where that cannot be read."""
    tick = os.sysconf('SC_CLK_TCK') if hasattr(os, 'sysconf') else 100
    total, todo, seen = 0.0, [int(pid)], set()
    try:
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            try:
                f = open(f'/proc/{p}/stat').read().rsplit(')', 1)[1].split()
            except FileNotFoundError:
                continue
            total += (int(f[11]) + int(f[12]) + int(f[13]) + int(f[14])) / tick
            todo += plat.children(p)
    except (OSError, ValueError, IndexError):
        return None
    return total


_out_seen: dict[str, int] = {}  # session id → bytes its process tree had written at stalled()'s last look


def tree_out(pid: int) -> int | None:
    """Bytes `pid` and its descendants wrote so far (Linux /proc/<pid>/io wchar), or None where unreadable.
    T100: a tool that waits on a remote build or a network fetch uses little CPU but its output still grows."""
    total, todo, seen, read = 0, [int(pid)], set(), False
    try:
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            try:
                for line in open(f'/proc/{p}/io'):
                    if line.startswith('wchar:'):
                        total += int(line.split()[1])
                        read = True
            except (FileNotFoundError, PermissionError):
                pass
            todo += plat.children(p)
    except (OSError, ValueError):
        return None
    return total if read else None


def stalled(pid: int, sid: str, limit: int) -> str | None:
    """Why a live session looks stuck, else None: quiet for `limit` seconds with no tool running (a prompt or
    a dialog the idle hook never sees), or with a tool running whose process tree used no CPU and wrote no output (a hung tool).
    A tool's run writes nothing to the transcript, so the quiet counts from the last look that saw the tool
    working (B1096: a 2 h test suite burning CPU is alive; openmx's P38: a test run then a minute's thinking is
    not 21 minutes at a prompt). Where CPU cannot be read, a running tool counts as working.
    """
    transcript_drift(sid)
    t = transcript(sid)
    now = time.time()
    quiet = now - os.path.getmtime(t) if t and os.path.exists(t) else 0
    if busy := bool(plat.children(pid)):
        cpu, before = tree_cpu(pid), _cpu_seen.get(sid)
        if cpu is not None:
            _cpu_seen[sid] = cpu
        out, out_before = tree_out(pid), _out_seen.get(sid)
        if out is not None:
            _out_seen[sid] = out
        grew = out is not None and out_before is not None and out > out_before
        if cpu is None or before is None or cpu > before + 0.5 or grew:
            _busy_at[sid] = now
    else:
        _cpu_seen.pop(sid, None)
        _out_seen.pop(sid, None)
    idle = min(quiet, now - _busy_at.get(sid, 0))
    if idle > limit:
        return f'no transcript activity for {int(quiet // 60)} min' + \
               (f', its tool used no CPU for {int(idle // 60)} min' if busy else ' at a prompt')
    return None


KNOWN_ENTRIES = ('user', 'assistant')  # the transcript entry types stalls, cut-offs, stats and the feed read
DRIFT_ENTRIES = 20  # entries a live session writes with none of KNOWN_ENTRIES before that is taken for drift (B45)
_shape_seen: set[str] = set()  # sessions whose transcript shape `transcript_drift` has settled


def transcript_drift(sid: str) -> bool:
    """B45 spot 1: a live session's transcript holds DRIFT_ENTRIES entries and none of a type agent-runner
    knows (KNOWN_ENTRIES): Claude Code changed their shape, and stall detection, cut-off resumes and session
    stats would go quiet without a word. Says so once per Claude Code version (`claude_drift`); True when it
    did. Each session is settled once: a known entry, or the warning."""
    if sid in _shape_seen or C is None:
        return False
    n, version, seen = 0, '', set()
    for d in entries(sid, skip_bad=True):
        if not isinstance(d, dict):
            continue
        if d.get('type') in KNOWN_ENTRIES:
            _shape_seen.add(sid)
            return False
        n += 1  # the whole transcript is read: a resumed or compacted session may open with many other entries
        version = version or str(d.get('version') or '')
        seen.add(str(d.get('type')))
    if n < DRIFT_ENTRIES:
        return False
    _shape_seen.add(sid)
    types = sorted(seen)
    return claude_drift('transcript', f"its transcript entries (a live session's {n} are of type "
                        f"{', '.join(types[:5]) or 'none'}, none user or assistant)",
                        'stall detection, resuming a cut-off session and session stats', version)


RESUMES_MAX = 3  # resumes of one session before a cut-off is taken for the end of it
NOT_RESUMED = {'invalid_request', 'authentication_failed', 'billing_error'}  # would fail again


def cut_off(sid: str, mid_turn: bool = False) -> str | None:
    """Why the session ended without finishing its turn, else None. An API error ends a turn in Claude Code
    and the idle stop then ends the session, though nothing was finished: the network dropped, or the API
    was down, or the account hit its usage limit. A request the API refused is not that: it would fail again. With `mid_turn`, also a transcript
    that stops inside a turn: the machine went down under it. A finished session ends on a turn it ended."""
    last = None
    for d in entries(sid, skip_bad=True):
        if d.get('type') in ('user', 'assistant') and not d.get('isSidechain') and not d.get('isMeta'):
            last = d
    if not last:
        return None
    m = last.get('message') if isinstance(last.get('message'), dict) else {}
    if last.get('isApiErrorMessage'):
        c = m.get('content')
        text = c if isinstance(c, str) else ' '.join(x.get('text', '') for x in c or [] if isinstance(x, dict))
        text = ' '.join(text.split())
        if last.get('error') in NOT_RESUMED:
            return None
        from agent_runner.no_commits import api_error  # B1215: a 4xx refusal (not 429) fails again on resume
        if api_error(text):
            return None
        return text[:160] or f'API error {last.get("error")}'
    if mid_turn and (last['type'] == 'user' or m.get('stop_reason') in (None, 'tool_use')):
        return 'its transcript stops mid-turn'
    return None


def queue_resume(tid: str, n: int, sid: str, why: str) -> None:
    C.notes(f'{tid}.resume').write_text(json.dumps({'slot': n, 'sid': sid, 'why': why}), encoding='utf-8')


HEADER = re.compile(r'^=== (\S+) (\S+) (?:session|resume|woken) (\S+)')


def resumes(n: int, sid: str) -> int:
    """How often session `sid` has been resumed (its slot log's resume headers)."""
    try:
        with open(C.notes(f'slot{n}.log'), encoding='utf-8', errors='replace') as f:
            return sum(1 for l in f if l.startswith('=== ') and f' resume {sid} ' in l)
    except OSError:
        return 0


def last_session(tid: str) -> tuple[int, str] | None:
    """(slot, session) of task `tid`'s latest session, from the slot logs' headers."""
    best = None
    for f in C.notes().glob('slot*.log'):
        if not re.fullmatch(r'slot\d+', f.stem):
            continue
        with open(f, encoding='utf-8', errors='replace') as fh:
            for l in fh:
                if (m := HEADER.match(l)) and m.group(2) == tid and (not best or m.group(1) >= best[0]):
                    best = (m.group(1), int(f.stem[4:]), m.group(3))
    return best and best[1:]


# the temp sweeps live in watch_temp.py (C94); names stay importable from here
from agent_runner.watch_temp import (SESSION_TMP_KEEP, SWEEP_EVERY, _swept, drop_session_tmp, project_slug, live_sessions,  # noqa: E402,F401
    end_orphans, newest_write, sweep_tmp)


MEM_EVERY = 10  # seconds between memory_watch's looks
from agent_runner.watch_mem import runner_procs, mem_hogs, gate_pids, shortage_turn  # noqa: E402,F401 - split out (C92), importable from here


def memory_watch() -> None:
    """End a runaway before it takes the machine (Linux): every MEM_EVERY s, `mem_hogs`' picks get SIGKILL,
    that process alone, so its gate or session sees one test die and goes on. A test that walked a looping
    tree in RAM held 52 GB in each of three slots' gates (openmx, 11-10), and the desktop's OOM handling
    ended other work for it."""
    while True:
        time.sleep(MEM_EVERY)
        try:
            shared_tools.prune()
            shared_tools.say_memory()  # B184: once, about a task that keeps waiting for memory
        except Exception as e:  # noqa: BLE001 - the next look tries again
            log(f'memory: {e}')
        if not (C.run['proc_max_gb'] or C.run['min_free_mem_gb']):
            continue
        try:
            info = {l.split(':')[0]: int(l.split()[1]) * 1024 for l in Path('/proc/meminfo').read_text().splitlines()}
            procs = runner_procs()
            hogs = mem_hogs(procs, info['MemAvailable'], info['MemTotal'], gate_pids(procs))
        except (OSError, ValueError, IndexError, KeyError):
            continue
        if any('min_free_mem_gb' in why for _, why in hogs) and not shortage_turn():
            hogs = []  # B1304a: another run's guard just acted on this shortage; one acts per machine
        for pid, why in hogs:
            rss, cmd = next((r, c) for p, r, c in procs if p == pid)
            cut, cwd = thread_names(pid), plat_cwd(pid)
            log(f'ended pid {pid}, {why}: {cmd}')
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
            home = str(SLOTS_DIR.resolve()) + os.sep
            where = cwd[len(home):].split(os.sep)[0] if cwd.startswith(home) else cwd
            for name in test_names(cmd.split(' ')[0], cut, cwd):
                log(f'{name}: the test it was running; a task to fix it is filed at the next merge')
                HOGS.setdefault(name, (f'{rss / GB:.0f}', where))


HOGS: dict[str, tuple[str, str]] = {}  # a test memory_watch ended -> (GB it held, the worktree): `file_flaky` files it


def plat_cwd(pid: int) -> str:
    try:
        return os.readlink(f'/proc/{pid}/cwd')
    except OSError:
        return ''


def thread_names(pid: int) -> set[str]:
    """The names of `pid`'s threads but its main one's: a Rust test binary names each test's thread after the
    test (cut to 15 characters by the kernel)."""
    try:
        main = Path(f'/proc/{pid}/comm').read_text().strip()
        return {n for t in Path(f'/proc/{pid}/task').iterdir() if (n := (t / 'comm').read_text().strip()) != main}
    except OSError:
        return set()


def test_names(exe: str, cut: set[str], cwd: str) -> list[str]:
    """The whole names of the tests whose threads are `cut`, from the binary's own `--list`; none when `exe`
    is not a test binary (a build, a tool) or no test matches."""
    if not cut or not exe:
        return []
    try:
        ls = sp.run([exe, '--list', '--format', 'terse'], capture_output=True, text=True, timeout=60,
                    cwd=cwd or None, stdin=sp.DEVNULL).stdout
    except (OSError, sp.SubprocessError, ValueError):
        return []
    names = [l[:-len(': test')] for l in ls.splitlines() if l.endswith(': test')]
    return sorted({n for c in cut for n in names if n.startswith(c)} if len(names) else set())


def live_session(sid: str) -> int | None:
    """The pid of a process still running session `sid` (its command line names it), or None: a session
    no run started (by hand, or by an older agent-runner) is not cut off however its transcript ends. POSIX
    only; the Windows terminals' job files name every session they started."""
    if plat.WINDOWS or not sid:
        return None
    for d in Path('/proc').iterdir():
        if d.name.isdigit() and int(d.name) != os.getpid() and (args := plat.cmdline(int(d.name))) \
                and sid in sids(args) and not any(a.startswith('--stop-') for a in args):
            return int(d.name)
    return None


def queue_cut_off(branch: str, slots: list[int]) -> dict[int, int]:
    """Startup: a slot still on task/<ID> whose session was cut off while no run was up (a reboot, the runner
    killed, the network down at its exit) is queued to resume instead of being reset for a new task.
    Returns {slot: pid} of the slots whose session still runs outside this run's slots (one an older
    agent-runner started, say): resuming it would put a second agent in the worktree, so the slot is
    held until that process ends."""
    open_ids = open_tasks(branch)
    waiting = queued()
    held = {}
    for n in slots:
        if n in waiting or not (SLOTS_DIR / f's{n}').is_dir():
            continue
        tid = git('branch', '--show-current', cwd=SLOTS_DIR / f's{n}').stdout.strip().removeprefix('task/')
        if tid not in open_ids or (last_session(tid) or (0,))[0] != n:
            continue
        sid = last_session(tid)[1]
        if pid := live_session(sid):
            held[n] = pid
            log(f'slot {n}: {tid}\'s session still runs (pid {pid}) outside this run\'s slots; slot held '
                f'until it ends')
        elif (why := cut_off(sid, mid_turn=True)) and resumes(n, sid) < RESUMES_MAX:
            queue_resume(tid, n, sid, why)
            log(f'slot {n}: {tid} was cut off while no run was up ({why}); it resumes there')
    return held


_api = [-1e9, True]


def api_down(said: set[str]) -> bool:
    """`api_up` is False: said once (in `said`) until it is up again."""
    if api_up():
        said.discard('api')
        return False
    if 'api' not in said:
        said.add('api')
        log('the API cannot be reached: nothing resumes or starts until it can')
    return True


def api_up(own: bool = False) -> bool:
    """Whether the agent's API can be reached (a TCP connect), checked at most every 10 s. A session started
    or resumed while it cannot be dies at its first call. True for another agent, with no role
    on Claude Code (F406h; `own`, B791: asked for a task whose own model is claude's, so checked all the same), or
    behind a proxy."""
    if not (own or claude_use.account(C)) or any(os.environ.get(k) for k in ('HTTPS_PROXY', 'https_proxy')):
        return True
    if time.time() - _api[0] >= 10:
        host = re.sub(r'^\w+://|[:/].*$', '', os.environ.get('ANTHROPIC_BASE_URL') or 'api.anthropic.com')
        try:
            socket.create_connection((host, 443), timeout=5).close()
            _api[1] = True
        except OSError:
            _api[1] = False
        _api[0] = time.time()
    return _api[1]


START_TRIES = 3  # a task whose session will not start is tried this many times in a run



# the upgrade block lives in watch_upgrade.py (C94); names stay importable from here
from agent_runner.watch_upgrade import (update_watch, update_notice, update_push, breaking, upgrade_argv,  # noqa: E402,F401
    installed_version, running_exe, clear_old_exe, uv_tool_dir, clear_old_tool_dir, upgrade, vtuple, auto_upgrade_due,
    auto_upgrade, latest_release, upgrade_at_start, restart_if_upgraded, code_tree, code_on_main, code_start,
    code_restart, watch_code, ask_restart, restart_run, handing_over, hand_over_run)
from agent_runner.watch_upgrade import (LATEST, VERSION, LATEST_SAID, UPDATE_EVERY, UPDATE_PUSHED, BREAKING_MINORS,  # noqa: E402,F401
    AUTO_UPGRADE, AUTO_TRIED, UPGRADED, RESTART_NEEDED, RESTART, CODE, HANDOVER_ENV, _on_windows, _move_exe_aside,
    _restore_exe, _uv_install_argv, _old_tool_dirs, _move_tool_dir_aside, _restore_tool_dir, _locked_file)


# the idle stop hook lives in watch_stop.py (C85); names stay importable from here
from agent_runner.watch_stop import (DONE_IDLE, WAITER_POLL, USER_ENTRY, stop_hook, context_peak, stop_waiter, full_mark, full_message,  # noqa: E402,F401
    finished, _user_entries, _wait_on)

# the usage caps and Claude login live in watch_usage.py (C93); names stay importable from here
from agent_runner.watch_usage import (USAGE_EVERY, USAGE_BACKOFF_MAX, LOGIN_CMD, _account, _account_login, _login_usage,  # noqa: E402,F401
    usage_login, usage_file, kept_usage, live_windows, keep_usage, known_usage, usage_fetch_file, usage_lock,
    usage_backoff, _fetch_usage, account_usage, config_login, _fetch_login_usage, login_usage, known_usage_disk,
    own_claude_login, claude_login, claude_login_line, usage_pct, weekly)
