"""B1141: a task's own `model:` field checked before its session starts. A value that cannot be a model name
(a note glued onto it, words, brackets) would fail every session with "There is an issue with the selected
model"; the task is blocked under Needs you instead, with the reason."""
import re

# haiku, sonnet, opus, a model id (claude-sonnet-4-5, gpt-5.1, qwen3:32b) or '<provider>:<model>': one token
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/@\[\]+-]*$')


def bad(value: str) -> str:
    """Why `value` is no model name, or '' when it may be one ('' itself is fine: no field)."""
    value = (value or '').strip()
    if not value or NAME.match(value):
        return ''
    return (f'DECIDE: Fix the model this task asks for; "{value[:60]}" is no model name (haiku, sonnet, opus '
            f'or a model id). Change its model with `plan edit` and unblock it.')


def own_model(tid: str, ls: list[str]) -> str:
    """The raw `model:` field of task `tid` in plan lines `ls`, '' when none."""
    from agent_runner import plan as P
    for _, _, t, rest, _ in P.iter_tasks(ls):
        if t == tid:
            return ', '.join(P.fields(rest).get('model', []))
    return ''


def stop_bad(tid: str, ls: list[str], todo=None) -> bool:
    """Block `tid` when its own model is bad; True when it did (the session must not start)."""
    why = bad(own_model(tid, ls))
    if why:
        from agent_runner import plan as P
        P.block(tid, why, todo=todo, after=[])
    return bool(why)


def refuse(n: int, tid: str, todo, lines, log) -> bool:
    """slots.start's guard: True (logged) when `tid` was blocked for its model and must not start."""
    try:
        if stop_bad(tid, lines(todo), todo=todo):
            log(f'slot {n}: {tid} not started: its model: field is no model name; blocked')
            return True
    except (OSError, SystemExit):
        pass
    return False
