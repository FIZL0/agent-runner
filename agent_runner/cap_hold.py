"""F468: the run held by the usage caps (`[run] session_max`, `weekly_max`), said plainly, and force for one task.

`run force` lets every task start past the caps; `run force ID` lets just that task start (FORCE_IDS, kept until
the run ends or it starts)."""

from __future__ import annotations

import datetime as dt

FORCE_IDS: set[str] = set()  # tasks `run force ID` lets start past the usage caps
CAPS = (('five_hour', '5-hour', 'session_max'), ('seven_day', 'weekly', 'weekly_max'))


def held_caps(use: dict, caps: dict) -> list[tuple[str, float, float, str]]:
    """The caps reached: [(its name, usage %, cap %, the window's key)]."""
    out = []
    for key, name, cap_key in CAPS:
        u, cap = use.get(key), caps.get(cap_key)
        if u is not None and cap is not None and u >= cap:
            out.append((name, u, cap, key))
    return out


def lifts_words(at: str, now: float) -> str:
    """'lifts 14:05' (today) or 'lifts Fri 09:00', from the endpoint's ISO `resets_at`; '' when unknown."""
    try:
        t = dt.datetime.fromisoformat(str(at).replace('Z', '+00:00'))
    except ValueError:
        return ''
    local = t.astimezone() if t.tzinfo else t
    today = dt.datetime.fromtimestamp(now).date() if now else dt.date.today()
    return 'lifts ' + local.strftime('%H:%M' if local.date() == today else '%a %H:%M')


def held_line(st: dict, caps: dict, now: float = 0) -> str:
    """The status headline when the usage caps hold new tasks, '' when they do not (or force is on)."""
    hit = held_caps(st.get('usage') or {}, caps)
    if not hit:
        return ''
    if st.get('forced'):  # B1256: say plainly the caps do not protect usage now
        return ('caps ignored: ' + '; '.join(f'{name} usage {u:.0f}% (cap {cap:.0f}%)' for name, u, cap, _ in hit)
                + '. New tasks still start (forced'
                + (f', {since_words(st["forced_since"], now)}' if st.get('forced_since') else '')
                + ', or started with --force; ends at the weekly reset); `force --off` holds them')
    resets = st.get('resets') or {}
    parts = []
    for name, u, cap, key in hit:
        lifts = lifts_words(resets.get(key, ''), now)
        parts.append(f'{name} usage {u:.0f}% (cap {cap:.0f}%)' + (f', {lifts}' if lifts else ''))
    ids = st.get('force_ids') or []
    return ('HELD by usage caps: ' + '; '.join(parts) + '. New tasks wait; `force` starts them all, `force ID` one'
            + (f' (forced: {", ".join(ids)})' if ids else ''))


def start_forced(flag: bool, keep: dict | None) -> bool:
    """B1256: whether the run starts past the caps: `run --force` turns force on (so STATE, status and
    `force --off` all see it), unless a restart carries what was set before (`force --off` stays off)."""
    on = bool(keep.get('forced', False)) if keep else bool(flag)
    FORCE_SINCE[0] = float((keep or {}).get('forced_since') or 0) if on else 0.0  # F879: a restart keeps when it went on
    return on


FORCE_SINCE = [0.0]  # F879: when force went on (epoch s), 0 while it is off; kept through a restart
WEEK = 7 * 86400


def _ts(at) -> float:
    try:
        return dt.datetime.fromisoformat(str(at).replace('Z', '+00:00')).timestamp()
    except ValueError:
        return 0.0


def force_since(forced: bool, since: float, now: float) -> float:
    """F879: when force went on: kept while it stays on, `now` when it just went on, 0 when it is off."""
    return (since or now) if forced else 0.0


def force_ended(since: float, weekly_resets_at, now: float) -> bool:
    """F879: force ends by itself at the next weekly reset: true once the weekly window that was
    current when force went on has reset (its next reset is more than a week after `since`), or,
    with no reading, once a week has passed."""
    if not since:
        return False
    nxt = _ts(weekly_resets_at) if weekly_resets_at else 0.0
    if nxt:
        return nxt - WEEK > since
    return now - since >= WEEK


def end_force_at_reset(forced: list, usage: dict, now: float) -> bool:
    """F879: the run's tick: track when force went on, and turn it off once the weekly usage has reset.
    True when it ended force just now."""
    FORCE_SINCE[0] = force_since(forced[0], FORCE_SINCE[0], now)
    week = (usage or {}).get('seven_day')
    if forced[0] and force_ended(FORCE_SINCE[0], week.get('resets_at') if isinstance(week, dict) else None, now):
        forced[0], FORCE_SINCE[0] = False, 0.0
        return True
    return False


def since_words(since: float, now: float) -> str:
    """'on since 14:05' (today) or 'on since Fri 09:00'; '' when force is off."""
    if not since:
        return ''
    t = dt.datetime.fromtimestamp(since)
    today = dt.datetime.fromtimestamp(now).date() if now else dt.date.today()
    return 'on since ' + t.strftime('%H:%M' if t.date() == today else '%a %d %b %H:%M')


def force_key(want: str) -> str:
    """The log line for `f <want>` when `want` is a task id: it joins FORCE_IDS ('' when it is not an id)."""
    tid = want.strip()
    if not tid or tid in ('on', 'off'):
        return ''
    FORCE_IDS.add(tid)
    return f'forced: {tid} may start past the usage caps'


def not_open(tid: str) -> str:
    """Why `force ID` refuses `tid` (it is no open task), '' when it is one."""
    from agent_runner.sched import open_tasks
    from agent_runner.state import C, default_branch
    return '' if tid in open_tasks(default_branch()) else f'{tid} is no open task: `{C.command} plan` lists them'


def cmd_force_id(tid: str) -> int:
    """`force ID`: just that open task may start past the usage caps, in the run that is up."""
    import sys
    from agent_runner.loop import send_key
    from agent_runner.state import init, run_up
    from agent_runner import state
    init()
    if not run_up():
        print(f'no run is up in this repository: `{state.C.command} run` starts one', file=sys.stderr)
        return 1
    if bad := not_open(tid):
        print(bad, file=sys.stderr)
        return 1
    send_key(f'f {tid}')
    print(f'sent to the run: f {tid} (it acts within a second; `{state.C.command} status` shows it)')
    return 0


def only_forced(open_ids: set[str], forced: set[str]) -> set[str]:
    """What a pick passes over while the caps hold: every open task but the forced ones."""
    return set(open_ids) - set(forced)


def limits_on(run) -> bool:
    """F488: `[run] usage_limits`, the master switch above session_max / weekly_max: off, the runner never reads
    the account's usage, never holds or falls back a task on the % caps and never asks about them."""
    return bool((run or {}).get('usage_limits', True))


# ---- B904: a slot whose agent hit the provider's usage limit is suspended until the reset

SUSPEND_FALLBACK = 3600  # s to wait when the limit's text names no reset


def suspended_mark(tid: str):
    from agent_runner import state
    return state.C.notes(f'{tid}.suspended')


def reset_of(sid: str, text: str, now: float) -> float:
    """When the usage limit session `sid` met (`text`) resets: the error's own reset, else what its words name,
    else SUSPEND_FALLBACK s from now."""
    from agent_runner import fallback as FB
    from agent_runner.slots import entries
    at = None
    for d in entries(sid, skip_bad=True):
        if (lim := FB.limit_of(d)) and lim[1]:
            at = lim[1]
    at = at or FB.reset_at(text, now)
    return at if at and at > now else now + SUSPEND_FALLBACK


def reset_passed(sid: str, now: float) -> bool:
    """B1184: the last usage limit session `sid` met names a reset that has passed: a resumed session still ends on
    that old error until its resume prompt is written, and is no reason to suspend it again."""
    from agent_runner import fallback as FB
    from agent_runner.slots import entries
    lim = None
    for d in entries(sid, skip_bad=True):
        lim = FB.limit_of(d) or lim
    return bool(lim and lim[1] and lim[1] <= now)


def release_devices(tid: str) -> list[str]:
    """The one-task devices task `tid` took in this project, made free for other tasks: their names."""
    from agent_runner import devices, state
    out = []
    try:
        held = devices.state_dir() / 'held'
        own = devices.project(state.C)
        for f in sorted(held.glob('*')) if held.is_dir() else []:
            h = devices._lease(f.name)
            if h and h.get('tid') == tid and h.get('root') == own:
                f.unlink(missing_ok=True)
                out.append(f.name)
    except (OSError, AttributeError, TypeError):
        pass
    return out


def suspend(n: int, tid: str, sid: str, pid: int, text: str, now: float | None = None) -> float:
    """Suspend slot n: its session met the usage limit (`text`). The mark says until when; the session and what it
    started (browser, simulator, dev servers: the reap's `end_orphans`) are ended, its devices freed; the reap
    queues its resume, which waits for the reset. Returns the reset epoch."""
    import json
    import time
    from agent_runner import plat, state
    now = time.time() if now is None else now
    until = reset_of(sid, text, now)
    suspended_mark(tid).write_text(json.dumps({'slot': n, 'sid': sid, 'until': until, 'why': text[:200]}),
                                   encoding='utf-8')
    freed = release_devices(tid)
    plat.terminate(pid)
    state.log(f'slot {n}: {tid} hit the usage limit ({text[:120]}): suspended until '
              f'{until_words(until, now)}; its session and tools are ended'
              + (f', {", ".join(freed)} freed' if freed else '') + '; it resumes after the reset', None, tid)
    return until


def suspend_capped(procs: dict, running: dict, now: float | None = None) -> list[str]:
    """Each live slot whose agent sits at the usage limit, with no fallback that took it over: suspended. The ids."""
    import time
    from agent_runner import fallback as FB, plat
    from agent_runner.config import finished_mark
    now = time.time() if now is None else now
    out = []
    for n, (pid, sid, _) in list(procs.items()):
        if n not in running or sid in FB.CAP_TOLD or not plat.alive(pid):
            continue
        tid = running[n][0]
        if suspended_mark(tid).exists() or ((m := finished_mark(n)) and m.exists()):
            continue
        text = FB.cap_text(sid)
        if text and reset_passed(sid, now):
            text = ''
        if not (text := text or FB.pane_cap(n)):  # B906: or the limit menu sits in its pane
            continue
        suspend(n, tid, sid, pid, text, now)
        out.append(tid)
    return out


def suspended_until(tid: str, now: float | None = None) -> float | None:
    """The reset task `tid` is suspended until; None when it is not (a past mark is dropped)."""
    import json
    import time
    now = time.time() if now is None else now
    try:
        d = json.loads(suspended_mark(tid).read_text(encoding='utf-8'))
        until = float(d['until'])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if until <= now:
        suspended_mark(tid).unlink(missing_ok=True)
        return None
    return until


def suspended_why(tid: str) -> str:
    """B906: why the reap resumes task `tid` though its transcript shows no cut-off: it was suspended at the usage
    limit (its pane's limit menu, say); '' when it was not."""
    return 'suspended at the usage limit' if suspended_until(tid) is not None else ''


def until_words(until: float, now: float) -> str:
    """'04:00' today, else 'Fri 04:00'."""
    t = dt.datetime.fromtimestamp(until)
    return t.strftime('%H:%M' if t.date() == dt.datetime.fromtimestamp(now).date() else '%a %H:%M')


def suspended_slots(now: float | None = None) -> dict[str, tuple[str, str]]:
    """{slot number: (task, 'Suspended until 04:00')} of the slots suspended until a usage reset."""
    import json
    import time
    from agent_runner import state
    now = time.time() if now is None else now
    out = {}
    try:
        marks = sorted(state.C.notes().glob('*.suspended'))
    except (OSError, AttributeError, TypeError):
        return out
    for f in marks:
        tid = f.name[:-len('.suspended')]
        if (until := suspended_until(tid, now)) is None:
            continue
        try:
            n = str(json.loads(f.read_text(encoding='utf-8'))['slot'])
        except (OSError, ValueError, KeyError, TypeError):
            continue
        out[n] = (tid, 'Suspended until ' + until_words(until, now))
    return out
