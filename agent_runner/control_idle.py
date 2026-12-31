"""C115: control sessions closed for being idle (B859), split from control_misc."""
from __future__ import annotations

import re
import time

from agent_runner import state  # state.C at call time


def idle_closed(n: int, sid: str, at: float) -> None:
    """Mark control session `n` (conversation `sid`, last active at `at`) as closed for being idle."""
    try:
        state.C.notes(f'control{n}.closed').write_text(f'{int(at)} {sid}\n', encoding='utf-8')
    except OSError:
        pass


def idle_closed_chats(quiet: float, now: float | None = None) -> dict[int, tuple[float, str]]:
    """{N: (last active, sid)} of the control sessions closed for being idle (`idle_closed`) that are not live
    again and whose last activity is under `quiet` s ago. A read only: an old mark is left (`end_control` drops it)."""
    from agent_runner.control import control_live
    now = time.time() if now is None else now
    out = {}
    if state.C is None:  # no repository yet
        return out
    for f in state.C.notes().glob('control*.closed'):
        if not (m := re.fullmatch(r'control(\d+)\.closed', f.name)):
            continue
        n = int(m[1])
        try:
            at_s, _, sid = f.read_text(encoding='utf-8').strip().partition(' ')
            at = float(at_s)
        except (OSError, ValueError):
            continue
        if not control_live(n) and quiet > 0 and now - at < quiet and sid:
            out[n] = (at, sid.strip())
    return out


STUCK_IDLE = 6 * 3600.0  # B1287: s; a turn the person or a tool left unanswered this long stops its process


def stuck_why(st: dict, cf: dict, now: float) -> str:
    """B1287: why control session state `st` (`control.control_state`) is a stuck turn whose process can stop: the
    person spoke last, or a tool turn never ended, quiet over STUCK_IDLE (and `control_idle`); '' for none. Its chat
    stays listed and a message resumes it (B859)."""
    idle, at = cf.get('idle') or 0, st.get('at') or 0
    if st.get('last') in ('person', 'tool') and idle and at and now - at >= max(STUCK_IDLE, idle):
        return f'stuck {int((now - at) // 3600)} h ({st["last"]} turn)'
    return ''


WAITING = 'waits on the person'  # F921: the why of a waiting chat whose process stops (its question is filed first)
WARM_MAX = 6  # F921: live control processes this run keeps at most; the least lately active idle ones stop first


def waiting_why(st: dict, cf: dict, now: float, kind: str) -> str:
    """F921: why a chat whose last message waits on the person (`kind`: 'a DECIDE question' or 'an open question')
    can stop its process: quiet `control_idle` or longer; '' to keep it. Its question stays under Needs you (filed
    by `control.close_controls`) and a message resumes the chat (B859)."""
    idle, at = cf.get('idle') or 0, st.get('at') or 0
    if idle and at and now - at >= idle:
        return f'{WAITING} ({kind}), idle {int((now - at) // 60)} min'
    return ''


def over_cap(idle: list[tuple[float, int]], live: int, cap: int = WARM_MAX) -> list[int]:
    """F921: the chats to stop so at most `cap` control processes stay warm: from `idle` [(last active, n)] of the
    live ones that may stop, the least lately active first, as many as `live` is over `cap`."""
    return [n for _, n in sorted(idle)[:max(0, live - cap)]]


def stop(n: int, pid: int, pidf, sid: str, st: dict, why: str, now: float, branch: str = '') -> bool:
    """Stop control session `n`'s process (B26), its transcript kept: a message resumes it (B859). F921: a chat
    whose last message waits on the person has its question filed under Needs you first; False (kept) when that
    could not be done now."""
    from agent_runner import control_harness, control_misc, plat
    from agent_runner.control import OPEN_PHRASES, control_link, decide_question, file_control_ask, log, open_question
    if st.get('last') == 'claude' and (q := decide_question(st['text']) or open_question(st['text'], OPEN_PHRASES)
                                       or ((st['text'] or '').rstrip(' *_`)"\'\n').endswith('?') and
                                           ' '.join((st['text'] or '').split())[-240:])):
        if not (ids := file_control_ask(n, sid, q, control_link(st.get('bridge') or ''), branch)):
            return False
        why = f'{why}; its question waits under Needs you as {ids}'
    plat.terminate(pid)
    pidf.unlink(missing_ok=True)
    control_misc.idle_closed(n, sid, st['at'] or now)  # B859: listed in Quiet until chat_quiet passes
    log(f'control {n}: closed, {why} (transcript kept: {control_harness.resume_hint(sid)})')
    return True


LRU_WHYS = ('active lately', 'it waits on the person: a DECIDE question', 'it waits on the person: an open question')


def may_stop(warm: list, st: dict, why: str, n: int, pid: int, sid: str, now: float) -> None:
    """F921: add kept chat `n` to `warm` when only quiet keeps it (not renamed, on a page, mid-turn or running tasks)."""
    if st.get('last') == 'claude' and why in LRU_WHYS:
        warm.append((st.get('at') or now, n, pid, sid, st))


def cap_warm(warm: list, live: int, now: float, branch: str = '') -> list[tuple[int, str, str]]:
    """F921: stop the least lately active of `warm` (`may_stop`) while over WARM_MAX of `live` control processes."""
    from agent_runner.state import C
    out = []
    for n in over_cap([(at, n) for at, n, *_ in warm], live):
        _, _, pid, sid, st = next(w for w in warm if w[1] == n)
        why = f'over {WARM_MAX} warm chats, least lately active'
        if stop(n, pid, C.notes(f'control{n}.pid'), sid, st, why, now, branch):
            out.append((n, 'closed', why))
    return out
