"""B1193: when a [run.tools] entry is added or changed, the CONFIRM tasks and by-hand checks it can run are matched to it
and queued with `needs:` that tool. A check is otherwise matched only once, when its task ends (`outcome.by_tool`), so
a tool configured later never picked up what was already waiting on a person.

One round (`round_`, from `until_watch.tick`'s thread): a digest per [run.tools] entry (check, label, connect,
description) is kept in the notes file tool-rematch.json; only entries whose digest is new act. With no notes file
every entry is new once, so tools configured before this existed are covered too. A digest is saved only after its
matches were queued, so a round that could not commit is tried again.

Matching is `outcome.tool_for` over ALL tools (so the first, best answer wins), acting only when the answer is a new or
changed entry. A check stays with the person when its words say it was tried there, match
`outcome_triage.PERSON_ONLY`, or name as forbidden (the rules file, B1143) the very tool matched; a forbidden name of
another resource does not hold it back. DECIDE, BLOCKED and shelved asks are left alone."""

from __future__ import annotations

import hashlib
import json
import os
import re

from agent_runner import outcome, outcome_limits, outcome_triage
from agent_runner import plan as P
from agent_runner import state as S

NOTES = 'tool-rematch.json'
KEYS = ('check', 'label', 'connect', 'description')


def digest(t) -> str:
    t = t if isinstance(t, dict) else {}
    return hashlib.sha1(json.dumps({k: str(t.get(k) or '') for k in KEYS}, sort_keys=True).encode()).hexdigest()[:16]


def read(c) -> dict:
    try:
        d = json.loads(c.notes(NOTES).read_text(encoding='utf-8'))
    except (OSError, ValueError, AttributeError):
        return {}
    return d if isinstance(d, dict) else {}


def write(c, d: dict) -> None:
    f = c.notes(NOTES)
    tmp = f.with_suffix('.json-tmp')
    try:
        tmp.write_text(json.dumps(d, indent=1), encoding='utf-8')
        os.replace(tmp, f)
    except OSError as e:
        S.log(f'could not note the tool digests ({e})')


def changed(tools: dict, notes: dict) -> dict[str, str]:
    """{name: digest} of the [run.tools] entries whose digest is not the one noted."""
    seen = notes.get('digests') or {}
    return {n: d for n, t in tools.items() if seen.get(n) != (d := digest(t))}


def name_of(label: str, tools: dict) -> str:
    """The [run.tools] name `tool_for`'s answer (a label, else the name) stands for."""
    for n, t in tools.items():
        if label == n or (isinstance(t, dict) and str(t.get('label') or '') == label):
            return n
    return ''


def held(words: str, name: str, label: str, banned) -> bool:
    """The check stays with the person: tried there, a person-only step, or the matched tool itself is forbidden."""
    if re.search(r'\btried\b', words or '', re.I) or outcome_triage.PERSON_ONLY.search(words or ''):
        return True
    own = {name.lower(), label.lower()}
    return any(n in own for n in banned if outcome_limits.names_forbidden(words, [n]))


def match(words: str, tools: dict, new: dict, banned) -> str:
    """The new or changed tool's name that should run the check `words`; '' when none (or it stays held)."""
    label = outcome.tool_for(words, tools)
    name = name_of(label, tools) if label else ''
    if not name or name not in new or held(words, name, label, banned):
        return ''
    from agent_runner import prompts
    if prompts.phone_tool(name, label):  # F855: phone checks run on the simulator, no needs: iphone15 follow-up
        return ''
    return name


def confirm_picks(asks, tools: dict, new: dict, banned, notes: dict) -> list[tuple[str, str, str]]:
    """(task id, tool name, the CONFIRM's words) for each open, unshelved CONFIRM a new or changed tool can run; one
    already reopened for that tool's digest is not picked again."""
    done = notes.get('confirms') or {}
    out = []
    for a in asks:
        if a[0] != 'CONFIRM' or a[6]:
            continue
        if (name := match(a[3], tools, new, banned)) and (done.get(a[1]) or {}).get(name) != new[name]:
            out.append((a[1], name, a[3]))
    return out


def reopen_note(name: str, tools: dict, what: str) -> str:
    t = tools.get(name)
    label = str(t.get('label') or name) if isinstance(t, dict) else name
    return f'reopened: {label} ([run.tools.{name}]) can run the check asked of a person: {what}'


def apply_confirm(tid: str, name: str, note: str, todo=None) -> None:
    """Reopen the CONFIRM task `tid` with `needs: name` added and `note` on it; its Needs you card closes."""
    todo, _ = P.ensure(todo)
    ls = P.lines(todo)
    have = P.fields(ls[P._find(ls, tid)]).get('needs', [])
    P.edit(tid, keyed=f' | needs: {", ".join(dict.fromkeys([*have, name]))}', todo=todo)
    P.unblock(tid, note, todo=todo)


def hand_round(c, tools: dict, new: dict, banned, add) -> tuple[bool, set[str]]:
    """Queue each by-hand check a new or changed tool can run as a T task with --needs; a check leaves the list only
    once that worked. (anything changed, the names some check could not be queued for)."""
    r = outcome._read(c, outcome.HAND)
    items = r.get('items') or {}
    moved, failed = False, set()
    for t, v in list(items.items()):
        keep = []
        for ch in v.get('checks') or []:
            name = match(ch, tools, new, banned)
            if not name:
                keep.append(ch)
                continue
            title = outcome_triage.plain(v.get('title') or t)
            if add(['T', f'Run the check {t} ({title}) left by hand on {name}: {ch}. Check: {ch}, on {name}',
                    '--needs', name, '--pri', 'low']):
                moved = True
                continue
            failed.add(name)
            keep.append(ch)
        if keep:
            v['checks'] = keep
        else:
            del items[t]
    if moved:
        outcome._file(c, outcome.HAND).write_text(json.dumps({**r, 'items': items}), encoding='utf-8')
    return moved, failed


def round_(branch: str, c=None, reopen=None, add=None, todo=None) -> list[str]:
    """One round: the ids reopened or queued for, over the tools whose digest is new. Never raises."""
    c = c or S.C
    tools = outcome._tools(c)
    notes = read(c)
    new = changed(tools, notes)
    if not new:
        if set(notes.get('digests') or {}) - set(tools):  # a removed tool: forget it, so re-adding it acts
            write(c, {**notes, 'digests': {n: d for n, d in notes['digests'].items() if n in tools}})
        return []
    banned = outcome_limits.forbidden(c)
    add = add or (lambda argv: outcome_triage._add(c, argv))
    if reopen is None:
        from agent_runner.land import reopen_for_tool as reopen
    picks = confirm_picks(P.asks(todo) if todo else P.asks(), tools, new, banned, notes)
    failed: set[str] = set()
    got = reopen(branch, [(t, n, reopen_note(n, tools, w)) for t, n, w in picks]) if picks else []
    confirms = dict(notes.get('confirms') or {})
    for t, n, _ in picks:
        if t in got:
            confirms[t] = {**(confirms.get(t) or {}), n: new[n]}
        else:
            failed.add(n)
    _, hand_failed = hand_round(c, tools, new, banned, add)
    failed |= hand_failed
    digests = {n: d for n, d in (notes.get('digests') or {}).items() if n in tools}
    digests.update({n: d for n, d in new.items() if n not in failed})
    write(c, {**notes, 'digests': digests, 'confirms': confirms})
    for t, n, _ in picks:
        if t in got:
            S.log(f'{t}: reopened with needs: {n} (the tool can run its CONFIRM)')
    return list(got)
