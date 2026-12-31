"""F598: a control session that was started but never got a message is closed after UNUSED_IDLE s.

The run page hides such a chat from its list (all but the open one); here the run ends its process and its
controlN.pid, with no idle-closed mark, so it does not come back in Quiet."""
import time

from agent_runner import state

UNUSED_IDLE = 600.0  # s


def unused(n: int, sid: str) -> bool:
    """Whether control session `n` (conversation `sid`) never got a message: no person turn in its transcript,
    no turn under way, and nothing waiting in its inbox (controlN.in, controlN.in.lock)."""
    from agent_runner import control as K
    from agent_runner.slots import entries, transcript
    for suffix in ('in', 'in.lock'):
        f = state.C.notes(f'control{n}.{suffix}')
        try:
            if f.exists() and (suffix == 'in.lock' or f.stat().st_size):
                return False
        except OSError:
            return False
    if not sid or not transcript(sid):
        return True
    st = _cs(sid)
    return not st['said'] and st['last'] in ('', 'claude') and not st['running'] and not K.control_renamed(st, n)


def close(n: int, pid: int, pidf, sid: str, now: float | None = None, out: list | None = None) -> bool:
    """Close control session `n` when `unused` and its pid file is UNUSED_IDLE old; True when it was closed, added to `out` as (n, 'closed', why)."""
    from agent_runner import control_held, plat
    if sid and control_held.holds(sid):  # B170: its messages wait for a usage limit
        return False
    from agent_runner.control import log
    now = time.time() if now is None else now
    try:
        if now - pidf.stat().st_mtime < UNUSED_IDLE or not unused(n, sid):
            return False
    except (OSError, ValueError, KeyError):
        return False
    plat.terminate(pid)
    pidf.unlink(missing_ok=True)
    why = f'never got a message in {int(UNUSED_IDLE // 60)} min'
    log(f'control {n}: closed, {why}')
    if out is not None:
        out.append((n, 'closed', why))
    return True


def _cs(sid):
    """C114: the session's parsed state, cached by transcript size and mtime."""
    from agent_runner.control_cache import cached_state
    return cached_state(sid)
