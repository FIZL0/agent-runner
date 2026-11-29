"""F558: a run control from the run page (start, pause, go on, slots, force, stop) reaches the run at once.

The control's command leaves its key in KEYS; the run's key watcher (`stop_now.watch`) looks for it every quarter
second. When the page is served by the run's own process, `nudge` has the run take that key now, in this thread,
and wakes the loop, instead of waiting for the watcher's next look or the loop's next tick."""
from __future__ import annotations

FAST = frozenset({'start', 'pause', 'go_on', 'slot_add', 'slot_remove', 'slots_set', 'force', 'caps_on',
                  'stop', 'stop_now', 'stop_undo'})


def nudge(key: str) -> bool:
    """Have the run in this process take control `key`'s key now; False when no run is up here (or `key` is not one)."""
    if key not in FAST:
        return False
    from agent_runner import stop_now
    from agent_runner import state as S
    if not stop_now.ON_KEYS:
        return False
    try:
        stop_now.ON_KEYS[0]()
    except Exception:  # noqa: BLE001 - the watcher takes it on its next look
        S.WAKE.set()
    return True
