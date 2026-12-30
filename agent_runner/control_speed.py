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


def in_process(argv: list[str]) -> tuple[int, str] | None:
    """B1300: do FAST control command `argv` in this process when the run is up here (the page is served by the run's
    own process): (exit code, what the command would print), as `cmd_key` and `cmd_stop` do. None: run it as a command
    (no run here, or a command not done here: `start`, `stop --force`, `force ID`, `pause --all`)."""
    from agent_runner import stop_now
    if not stop_now.ON_KEYS:
        return None
    from agent_runner.loop import send_key
    from agent_runner.state import ask_stop, C
    cmd, rest = (argv[0], list(argv[1:])) if argv else ('', [])
    if cmd in ('pause', 'force') and rest in ([], ['--off']):
        keys = [f'{cmd[0]} {"off" if rest else "on"}']  # the person's press: no agent above it to keep running (B1054)
    elif cmd == 'slots' and len(rest) == 1:
        keys = [f'slots {rest[0]}']
    elif cmd == 'stop' and rest == ['--undo']:
        send_key('s off')
        return 0, 'stop taken back'
    elif cmd == 'stop' and not rest:
        from agent_runner import page_only
        ask_stop(f'{C.command} stop')
        return 0, (f'asked the run to stop ({C.notes("STOP")}); it exits once the running tasks are merged'
                   + ('; its page stays up' if page_only.kept() else ''))
    else:
        return None
    send_key(*keys)
    return 0, f'sent to the run: {", ".join(keys)} (it acts within a second; `{C.command} status` shows it)'
