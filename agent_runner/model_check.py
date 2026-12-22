"""B1141: a task's own `model:` field checked before its session starts. A value that cannot be a model name
(a note glued onto it, words, brackets) would fail every session with "There is an issue with the selected
model". B1201: such a task never reaches Needs you for it: it runs on the default model instead, and a session
that stops on a model its account cannot use (a name that is one, but not available) goes on with the default."""
import re

# haiku, sonnet, opus, a model id (claude-sonnet-4-5, gpt-5.1, qwen3:32b) or '<provider>:<model>': one token
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/@\[\]+-]*$')

# B1201: what Claude Code (and an API) says when the model it was given cannot be used
UNAVAILABLE = re.compile(r"issue with the selected model|model[^.]{0,80}\b(?:not (?:available|found|supported)|"
                         r"does not exist|may not exist)|not_found_error.{0,40}model", re.I)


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
    """Block `tid` when its own model is bad; True when it did. B1201: the run no longer calls it (`refuse`
    starts the task on the default model instead)."""
    why = bad(own_model(tid, ls))
    if why:
        from agent_runner import plan as P
        P.block(tid, why, todo=todo, after=[])
    return bool(why)


def refuse(n: int, tid: str, todo, lines, log) -> bool:
    """slots.start's guard. B1201: never True any more: a task whose `model:` field is no model name is logged
    and starts on the default model (`slots.task_model` leaves the field out), not blocked under Needs you."""
    try:
        if (own := own_model(tid, lines(todo))) and bad(own):
            log(f'slot {n}: {tid}: its model: field "{own[:60]}" is no model name; it runs on the default model')
    except (OSError, SystemExit):
        pass
    return False


def unavailable(text: str) -> bool:
    """B1201: `text` (a session's last API error) says its model cannot be used."""
    return bool(text and UNAVAILABLE.search(text))


def last_error(sid: str) -> str:
    """The text of session `sid`'s last turn when that is an API error; '' otherwise."""
    from agent_runner.slots import entries
    last = None
    for d in entries(sid, skip_bad=True):
        if d.get('type') in ('user', 'assistant') and not d.get('isSidechain') and not d.get('isMeta'):
            last = d
    if not last or not last.get('isApiErrorMessage'):
        return ''
    m = last.get('message') if isinstance(last.get('message'), dict) else {}
    c = m.get('content')
    return ' '.join((c if isinstance(c, str) else ' '.join(x.get('text', '') for x in c or [] if isinstance(x, dict))
                     ).split())


def default_for(tid: str, model: str, c) -> str:
    """The model `tid` goes on with after `model` failed: its kind's, else `[models] code`; '' when that is
    `model` itself (nothing else to try)."""
    for m in (c.task_model(tid), c.models.get('code') or ''):
        if m and m != model:
            return m
    return ''


def retry_due(tid: str, sid: str, model: str, c) -> tuple[str, str] | None:
    """B1201: (default model, why) when session `sid` of `tid`, on `model`, stopped because that model cannot be
    used; None otherwise, or when `model` is the default already."""
    if not unavailable(text := last_error(sid)) or not (to := default_for(tid, model, c)):
        return None
    return to, f'its model {model} cannot be used ({text[:120]})'
