"""F570: a task's outcome on `done`, so a task that ends partial, not possible or with a skipped check does not close
silently as done.

F674: the agent says it with `done`'s flags only, never with lines in the commit message: `--result
fixed|partial|not-possible`, `--skipped-check "<check>" --by person|device|runner` (repeatable, in pairs),
`--leftover`, `--filed IDS`, `--next "<idea>"`, `--did "<one line>"` and, on a bug (B) task, `--reproduced yes|no`.
Anything but fixed, a check the runner could have run and any leftover keep <notes>/outcome/ID.json; once the task
lands Needs you lists the item `outcome-ID` (label OUTCOME): what the task asked, the journal's first lines and where
the journal is, and three answers stored as option-tasks (`option_tasks`): Accept as is / Queue the next idea / Drop
the bug. Checks `--by person|device` go to one 'Try these by hand' list (`outcome-by-hand`), not one card each.
`plan confirm outcome-ID` closes an item; `plan shelve` hides it.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
from pathlib import Path

from agent_runner import plan_concepts
from agent_runner import plan as P
from agent_runner import state as S
from agent_runner import outcome_limits

LABEL = 'OUTCOME'
PREFIX = 'outcome-'
RESULT_FLAGS = ('fixed', 'partial', 'not-possible')
BY = ('person', 'device', 'runner')
REPRODUCED = ('yes', 'no', 'obvious')  # F776: obvious, a plain code fix that needs no recreation
STILL_BROKEN = 'Still broken'  # F776: the person tried it and the bug is still there: the task comes back
ANSWERS = ('Accept as is', "Queue the journal's next idea", 'Drop the bug')
HAND = 'by-hand'  # the one 'Try these by hand' list: outcome-by-hand
HAND_TITLE = 'Try these by hand'
HAND_ANSWER = 'Tried them all'
EXCERPT = 6
CLOSE = 'Close, it is fine'  # F673: the buttons the card shows; ANSWERS stay the stored option keys
QUEUE = 'Queue: '
DROP = 'Drop the bug'
FIX = 'Fix it'  # F712: first, so the main (highlighted) button, no '(recommended)' text; queues a follow-up fix task after the source task
FIX_ANSWER = 'Fix it'
FINE = 'It is fine'  # F746: a skipped-check-only card's buttons say what happens; no Fix it, nothing failed
CHECK_TASK = 'Queue a task to check it'


def check_only(r: dict) -> bool:
    """F746: an outcome whose only news is a skipped check: nothing failed, nothing left behind."""
    return r.get('result') == 'check skipped' and bool(r.get('checks')) and not r.get('leftover')


def check_title(r: dict) -> str:
    """F746: a skipped-check card's title names what to look at, not the task's did line."""
    checks = [c for c in r.get('checks') or [] if c]
    more = f' (and {len(checks) - 1} more)' if len(checks) > 1 else ''
    return f'Check: {checks[0]}{more}' if checks else ''


def buttons(tid: str, r: dict) -> list[str]:
    """F673: the outcome card's buttons: close; queue the journal's next idea, named, when there is one; drop, on a
    bug (B) task only."""
    idea = ' '.join((r.get('idea') or '').split())
    if check_only(r):  # F746
        return [FINE, CHECK_TASK]  # F840a: a by-hand check carries two options; the next idea stays in the text
    fix = [] if r.get('result') == NOT_REPRODUCED else [FIX]  # F720: no 'Fix it' where nothing was found wrong
    still = [STILL_BROKEN] if r.get('result') == NOT_REPRODUCED else []  # F776: the person tried it: still there
    return fix + still + [CLOSE] + ([QUEUE + idea] if idea else []) + ([DROP] if is_bug(tid) else [])


def answer_of(said: str) -> str:
    """F673: the stored answer a button means ('' when none): old and new button names alike."""
    s = said.strip().casefold()
    if s == FIX.casefold():
        return FIX_ANSWER
    if s == CHECK_TASK.casefold():  # F746
        return CHECK_TASK
    if s in (CLOSE.casefold(), FINE.casefold()):
        return ANSWERS[0]
    if s == HAND_ANSWER.casefold():  # B1055: the by-hand list's one button
        return HAND_ANSWER
    if s.startswith(QUEUE.strip().casefold()) or s == ANSWERS[1].casefold():
        return ANSWERS[1]
    if still_broken(said):  # F776 (after Queue: an idea may say 'again')
        return STILL_BROKEN
    return next((a for a in ANSWERS if a.casefold() == s), '')


def item_id(tid: str) -> str:
    return PREFIX + tid


def task_of(oid: str) -> str:
    tid = oid[len(PREFIX):] if (oid or '').startswith(PREFIX) else ''
    return tid if re.fullmatch(r'\w[\w.-]*', tid) else ''


def _ids(s) -> list[str]:
    return [i for i in re.split(r'[,\s]+', s or '') if i]


def from_flags(result: str | None = None, skipped=(), by=(), leftover: str | None = None, filed: str | None = None,
               next: str | None = None, did: str | None = None, reproduced: str | None = None) -> dict:
    """The outcome from `done`'s flags (check them first with `refusal`): {'result', 'checks' (skipped checks the
    runner could run), 'by_hand' (checks for a person or a device), 'leftover', 'filed', 'next', 'did',
    'reproduced'}. No --result reads as fixed."""
    res = 'not possible' if (result or 'fixed') == 'not-possible' else (result or 'fixed')
    checks = [' '.join(ch.split()) for ch, b in zip(skipped or (), by or ()) if b == 'runner']
    hand = [' '.join(ch.split()) for ch, b in zip(skipped or (), by or ()) if b in ('person', 'device')]
    if res == 'fixed' and checks:
        res = 'check skipped'
    return {'result': res, 'checks': checks, 'by_hand': hand, 'leftover': ' '.join((leftover or '').split()),
            'filed': _ids(filed), 'next': ' '.join((next or '').split()), 'did': ' '.join((did or '').split()),
            'reproduced': reproduced or ''}


def refusal(tid: str, result=None, skipped=(), by=(), filed=None, next=None, reproduced=None, prog='done',
            known=None, blocked=False) -> str | None:
    """Why `done` refuses these outcome flags, with the exact fix; None when they are fine. `known` the plan's task
    ids (None: not checked); `blocked` a `done --blocked`, which needs no --reproduced."""
    skipped, by = list(skipped or ()), list(by or ())
    if result is not None and result not in RESULT_FLAGS:
        fix = {'not possible': 'not-possible', 'check skipped': 'fixed --skipped-check "<check>" --by runner'}.get(
            ' '.join(result.lower().split()), '|'.join(RESULT_FLAGS))
        return f'{prog}: --result takes {"|".join(RESULT_FLAGS)}, not {result!r}: use --result {fix}. Nothing ticked.'
    if bad := [b for b in by if b not in BY]:
        return f'{prog}: --by takes {"|".join(BY)}, not {bad[0]!r}. Nothing ticked.'
    if len(skipped) != len(by):
        return (f'{prog}: each --skipped-check needs its own --by {"|".join(BY)} (got {len(skipped)} --skipped-check, '
                f'{len(by)} --by): e.g. --skipped-check "<check>" --by device. Nothing ticked.')
    if any(not ' '.join(s.split()) for s in skipped):
        return f'{prog}: --skipped-check names the check: --skipped-check "<the check>" --by device. Nothing ticked.'
    if known is not None and (gone := [i for i in _ids(filed) if i not in known]):
        return (f'{prog}: --filed {", ".join(gone)}: no such task in the plan. File the follow-up first with '
                f'plan add <KIND> "<what is left>", then give its id. Nothing ticked.')
    if result == 'partial' and not _ids(filed) and not ' '.join((next or '').split()):
        return (f'{prog}: a partial result says what is left: --filed <the follow-up ids you filed with plan add> '
                f'or --next "<the next idea>". Nothing ticked.')
    if reproduced is not None and reproduced not in REPRODUCED:
        return f'{prog}: --reproduced takes {"|".join(REPRODUCED)}, not {reproduced!r}. Nothing ticked.'
    if reproduced is not None and not is_bug(tid):
        return f'{prog}: --reproduced is for a bug (B) task; {tid} is not one: leave it out. Nothing ticked.'
    if reproduced is None and is_bug(tid) and not blocked:  # F776: a bug fix shows it failed before, or says why not
        return (f'{prog}: {tid} is a bug task: say whether a check failed on the main branch the way the person saw it: '
                f'--reproduced yes (it failed before and passes now), --reproduced obvious (a plain code fix, nothing '
                f'the person saw to recreate), or --reproduced no with --skipped-check "<the outcome to try>" --by '
                f'device|person (it stays under Needs you until the person confirms it). Nothing ticked.')
    return None


def needs_person(o: dict) -> bool:
    if o.get('result') == NOT_REPRODUCED and not (o.get('next') or o.get('checks') or o.get('leftover')):
        return False  # F720: nothing found wrong and nothing left: a Landed line only
    return bool(o.get('result', 'fixed').lower() != 'fixed' or o.get('checks') or o.get('leftover'))


def _file(c, tid: str) -> Path:
    return c.notes('outcome', f'{tid}.json')


def question(tid: str, title: str, o: dict) -> str:
    what = o['result'] if o['result'] != 'check skipped' else 'with a check skipped'
    if o['result'] == 'not reproduced':  # F648
        return f'{title} ({tid}) landed, but its bug was never reproduced: try it, is the bug gone?'
    return f'{title} ({tid}) ended {what}: what next?'


def summary(o: dict) -> str:
    parts = [] if o['result'] in ('fixed', 'check skipped', 'not reproduced') else [f'Ended {o["result"]}']
    left = o.get('next') or ('filed as ' + ', '.join(o['filed']) if o.get('filed') else '')
    if parts and left:  # F720: the headline says what is left, not only how it ended
        parts = [f'Left to do: {left}' if o['result'] == 'partial' else f'Not possible; left to do: {left}'
                 if o['result'] == 'not possible' else f'Ended {o["result"]}; left to do: {left}']
    if o['result'] == 'not reproduced':  # F648
        parts.append('bug never reproduced: try the fix')
    parts += [f'not checked: {c}' if c else 'a check not run' for c in o.get('checks') or []]  # F673
    if o.get('leftover'):
        parts.append(f'left behind: {o["leftover"]}')
    s = '; '.join(parts)
    return s[:1].upper() + s[1:]


def next_try(title, tid):
    """B1081: the 'Next try at <title> (<id>): ' head of a follow-up's text, never stacking an earlier one's."""
    t = (title or tid).strip()
    while True:
        m = re.match(r'Next try at (.*) \([A-Z]+\d+[a-z]*\):\s*(.*)$', t, re.S)
        if m:
            t = m.group(1).strip()
            continue
        m = re.match(r'Next try at\s+(.*)$', t, re.S)
        if not m:
            break
        t = m.group(1).strip()
    return f'Next try at {t or tid} ({tid}): '


def keep(c, tid: str, o: dict, title: str = '', journal: str = '', link: str = '', files=(),
         store_options=None, said: str = '') -> Path | None:
    """`done`: keep task `tid`'s outcome item when it needs a person, with its option-tasks; None when it does not."""
    if not needs_person(o):
        return None
    title = title or tid
    excerpt = [l for l in (journal or '').splitlines() if l.strip()][:EXCERPT]
    idea = o.get('next') or ''
    kind = re.match(r'[A-Z]+', tid)
    kind = kind.group(0) if kind and kind.group(0) in ('B', 'F', 'C', 'T', 'D') else 'B'
    text = next_try(title, tid) + (idea or f'another way, after it ended {o["result"]}')
    if files:
        text += f' | files: {", ".join(files)}'
    q = question(tid, title, o)
    opts = {ANSWERS[0]: [], ANSWERS[1]: [[kind, text]], ANSWERS[2]: []}
    if store_options:
        store_options(q, opts, f'outcome-{tid}')
    else:  # B920: `done` has no state.C; store under c's notes, where the server's option_tasks looks
        from agent_runner import option_tasks
        option_tasks.store(q, opts, f'outcome-{tid}', root=c.notes(option_tasks.DIR, 'x').parent, item=item_id(tid))
    f = _file(c, tid)
    f.write_text(json.dumps({**o, 'asked': title, 'journal': excerpt, 'link': link, 'idea': idea, 'question': q, 'said': said,
                             'files': list(files or ()),
                             'at': time.time(), 'shelved': False}), encoding='utf-8')
    return f


def _read(c, tid: str) -> dict:
    try:
        d = json.loads(_file(c, tid).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def keep_by_hand(c, tid: str, checks: list[str], title: str = '') -> None:
    """F674: add `tid`'s by-hand checks (--by person|device) to the one 'Try these by hand' list."""
    if not checks:
        return
    r = _read(c, HAND) or {'items': {}, 'shelved': False}
    checks = by_tool(c, tid, title, checks)
    seen = {_same(ch) for t, v in (r.get('items') or {}).items() if t != tid for ch in v.get('checks') or []}
    checks = [ch for ch in dict.fromkeys(checks) if _same(ch) not in seen and not seen.add(_same(ch))]
    if not checks:
        return
    r.setdefault('items', {})[tid] = {'title': title or tid, 'checks': list(checks), 'at': time.time()}
    from agent_runner import outcome_limits, outcome_triage
    r = outcome_limits.rollup(c, r, _tools(c), lambda argv: outcome_triage._add(c, argv),  # F798
                              skip=lambda ch, b=outcome_limits.forbidden(c): bool(outcome_limits.names_forbidden(ch, b)))
    _file(c, HAND).write_text(json.dumps(r), encoding='utf-8')


def _same(check: str) -> str:
    """F794: a check's words for spotting a duplicate: plain, lower case, no punctuation."""
    from agent_runner.outcome_triage import plain
    return ' '.join(re.findall(r'\w+', plain(check).lower()))


def by_tool(c, tid: str, title: str, checks: list[str]) -> list[str]:
    """F794: a by-hand check a configured shared tool ([run.tools]) can run is queued as a check task for an agent on
    that tool; the checks left are returned."""
    from agent_runner import outcome_limits, outcome_triage
    tools, left = _tools(c), []
    banned = outcome_limits.forbidden(c)  # B1143
    for ch in checks:
        tool = '' if outcome_limits.names_forbidden(ch, banned) else tool_for(ch, tools)
        if tool and not re.search(r'\btried\b', ch, re.I) and not outcome_limits.is_check_follow_up(title) and outcome_triage._add(
                c, ['T', f'Run the check {tid} ({outcome_triage.plain(title or tid)}) left by hand on {tool}: {ch}. '
                         f'Check: {ch}, on {tool}', '--after', tid, '--pri', 'low']):
            continue
        left.append(ch)
    return left


def by_hand(c, done=None) -> list[tuple[str, str, str]]:
    """The 'Try these by hand' list: (task id, its title, the check) for each landed task's by-hand check."""
    items = (_read(c, HAND).get('items') or {})
    if _read(c, HAND).get('triage'):
        return []  # F799: past [run] by_hand_max a triage task shortens the list; until it lands, no longer list
    if done is None:
        try:
            from agent_runner.ready import _ticked
            done = _ticked(c)
        except (OSError, SystemExit, AttributeError):
            done = set()
    seen: set[str] = set()  # F794: a check already listed (an older backlog) shows once
    return [(t, r.get('title') or t, ch) for t, r in items.items() if t in done for ch in r.get('checks') or []
            if _same(ch) not in seen and not seen.add(_same(ch))]


def _hand_summary(rows) -> str:
    return f'{len(rows)} check{"s" if len(rows) != 1 else ""} to try by hand'


# --- F747: a by-hand check a configured [run.tools] entry can run is the agent's; the rest are grouped by device ---
DEVICES = (('iPhone', r'iphone|\bios\b'), ('iPad', r'ipad'), ('Android phone', r'android'), ('Phone', r'phone'),
           ('TV', r'\btv\b'), ('Watch', r'watch'), ('Car', r'\bcar\b'), ('Printer', r'printer'))
BY_EYE = 'Anywhere'


def _tool_words(name: str, t: dict) -> list[str]:
    label = str((t or {}).get('label') or '')
    words = [name, re.sub(r'\d+$', '', name), label]
    parts = label.split()  # B1147b: a label's tail names it too ('15 Pro' of 'iPhone 15 Pro', 'Simulator')
    words += [' '.join(parts[i:]) for i in range(1, len(parts))
              if re.search(r'\d', ' '.join(parts[i:])) or len(' '.join(parts[i:])) >= 6]
    return [w.strip().lower() for w in words if len(w.strip()) >= 3]


IPHONE_WORDS = re.compile(r'\b(?:i?phone|ios|webkit|safari|lite app)\b', re.I)  # B1147b


def tool_for(check: str, tools: dict | None) -> str:
    """F747: the [run.tools] entry (its label, else its name) whose name or label the check names; '' when none.
    B1147b: else a check on a phone, iOS, iOS WebKit or the Lite app goes to the configured iPhone tool, if any."""
    low = (check or '').lower()
    for name, t in (tools or {}).items():
        if any(re.search(rf'(?<!\w){re.escape(w)}(?!\w)', low) for w in _tool_words(name, t if isinstance(t, dict) else {})):
            return str((t or {}).get('label') or name) if isinstance(t, dict) else name
    if IPHONE_WORDS.search(low) and not re.search(r'\b(?:android|ipad)\b', low):
        for name, t in (tools or {}).items():
            label = str((t or {}).get('label') or '') if isinstance(t, dict) else ''
            if re.search(r'iphone', f'{name} {label}', re.I):
                return label or name
    if IPHONE_WORDS.search(low) or re.search(r'\bipad\b', low):  # B1281: an iPad (or an iPhone with no phone tool)
        for name, t in (tools or {}).items():                    # is tried on the simulator first
            label = str((t or {}).get('label') or '') if isinstance(t, dict) else ''
            if re.search(r'simulator|ipad', f'{name} {label}', re.I) and not re.search(r'\bandroid\b', low):
                return label or name
    return ''


TRIED = re.compile(r'\btried\b', re.I)


def blocked_tool_refusal(why: str | None, tools: dict | None, prog: str = 'done') -> str | None:
    """B1281: why `done --blocked` refuses a CONFIRM or BLOCKED a configured [run.tools] entry can settle, unless it
    says what was tried there and why it could not work. A DECIDE is the person's choice: never refused here."""
    t = (why or '').strip()
    if not re.match(r'(?:CONFIRM|BLOCKED):', t) or TRIED.search(t):
        return None
    if tool := tool_for(t, tools):
        return (f'{prog}: --blocked {t[:60]!r}: this machine has the shared tool {tool} ([run.tools]), which can do '
                f'this. Try it there yourself (a busy tool: `run wait-for` it); if it truly cannot, say so on the line: '
                f'"<ask>: tried {tool}, <why it could not>". Nothing ticked.')
    return None


def device_of(check: str, tools: dict | None = None) -> str:
    """F747: the device heading a by-hand check goes under: a configured tool, a kind of device, else Anywhere."""
    if got := tool_for(check, tools):
        return got
    return next((d for d, rx in DEVICES if re.search(rx, check or '', re.I)), BY_EYE)


def _tools(c) -> dict:
    try:
        t = c.run.get('tools') or {}
    except AttributeError:
        t = {}
    return t if isinstance(t, dict) else {}


RAN = re.compile(r'\b(ran it|ran with|ran the|it passe[sd]|passes|passed|ran and)\b', re.I)
AGENT_CAN = re.compile(r'screenshot|\bbrowser|chromium|headless|\bdesktop\b|any machine|local server|\bcurl\b', re.I)
FILED_IN = re.compile(r'\b(?:filed(?: as)?|moved (?:on)?to|split (?:in)?to|follow-?up)[:\s]+((?:[A-Z]{1,2}\d+[a-z]?(?:\s*(?:,|and)\s*)?)+)')


def filed_in(message: str, tid: str = '') -> list[str]:
    """F772: task ids the done message names as filed or moved to ('filed B4', 'variations moved to F22')."""
    out = []
    for m in FILED_IN.finditer(message or ''):
        out += [i for i in re.findall(r'[A-Z]{1,2}\d+[a-z]?', m.group(1)) if i != tid]
    return list(dict.fromkeys(out))


def tool_refusal(skipped, by, tools: dict | None, prog: str = 'done') -> str | None:
    """F747: why `done` refuses a --by person|device check that a configured [run.tools] entry can run; None when
    none can, or the check says it was tried there. F772: also refuses a check its own words say was run or passed,
    and a by-hand check an agent can do here (a screenshot, a browser, any machine)."""
    for ch, b in zip(skipped or (), by or ()):
        if RAN.search(ch or ''):
            return (f'{prog}: --skipped-check {ch!r}: its words say the check was run. A check you ran is not '
                    f'skipped: drop this --skipped-check (and its --by). Nothing ticked.')
        if b in ('person', 'device') and AGENT_CAN.search(ch or '') and device_of(ch, tools) == BY_EYE:
            return (f'{prog}: --skipped-check {ch!r} --by {b}: an agent can do this here (run shot, a headless '
                    f'browser, a local server): do it yourself. Only steps that need a real device or a person go '
                    f'on the by-hand list. Nothing ticked.')
        if b in ('person', 'device') and (tool := tool_for(ch, tools)) and not re.search(r'\btried\b', ch, re.I):
            return (f'{prog}: --skipped-check {ch!r} --by {b}: this machine has the shared tool {tool} ([run.tools]), '
                    f'which can run it. Run the check there yourself; if it truly cannot, say what you tried: '
                    f'--skipped-check "<check>: tried {tool}, <why it could not>". Nothing ticked.')
    return None


def hand_groups(rows, tools: dict | None = None) -> list[tuple[str, list[str]]]:
    """F747: [(device heading, [its checks in plain words])], in first-seen order."""
    from agent_runner.outcome_triage import plain
    out: dict[str, list[str]] = {}
    for _t, title, ch in rows:
        out.setdefault(device_of(ch, tools), []).append(f'{plain(title)}: {plain(ch)}')
    return list(out.items())


def hand_hint(rows, tools: dict | None = None) -> str:
    """F747: the one line the closed by-hand card shows: how many checks, on which devices."""
    groups = hand_groups(rows, tools)
    return _hand_summary(rows) + ': ' + ', '.join(f'{len(chs)} {"on " + d if d != BY_EYE else "anywhere"}'
                                                  for d, chs in groups)


def detail(c, tid: str) -> str:
    """What the item says in full: what the task asked, its outcome, the journal's first lines and link."""
    if tid == HAND:
        rows = by_hand(c)
        return '\n'.join([f'{HAND_TITLE}:'] + [x for d, chs in hand_groups(rows, _tools(c))
                                               for x in [f'  {d}:'] + [f'    {ch}' for ch in chs]]) if rows else ''
    r = _read(c, tid)
    if not r:
        return ''
    out = [f'Asked: {r.get("asked") or tid}', summary(r)]
    if r.get('journal'):
        out += ['Journal:'] + [f'  {l}' for l in r['journal']]
    if r.get('link'):
        out.append(f'Journal: {r["link"]}')
    out.append(f'{r.get("question", "")} [{" / ".join(buttons(tid, r))}]')
    return '\n'.join(out)


def whole_title(rest: str) -> str:
    """B1053: a task's line, after its id, whole for the open card: without its ` | ` fields, noisy asides, bold
    and quote marks, but not cut at a width or its first sentence (a view with one line shortens it itself)."""
    t = plan_concepts._drop_asides(rest.split(' | ')[0])
    t = re.sub(r"[*`\"“”‘’]|(?<!\w)'|'(?!\w)", '', t)
    return re.sub(r' ([,.;:])', r'\1', ' '.join(t.split())).strip(' ,;:—-')


def whole_titles(*paths) -> dict[str, str]:
    """{id: its `whole_title`} from the plan files `paths`; a later file's line wins."""
    out = {}
    for f in paths:
        for _, _, tid, rest, _ in P.iter_tasks(P.lines(f)):
            out[tid] = whole_title(rest)
    return out


def asks(c=None, all: bool = False) -> list[tuple]:
    """The landed outcome items as Needs you items, in `ready.asks`'s shape, and the one 'Try these by hand' list."""
    c = c or S.C
    release_tick(c)
    try:
        files = sorted(c.notes('outcome', 'x').parent.glob('*.json'))
        if not files:
            return []
        from agent_runner.ready import _ticked
        done, titles = _ticked(c), whole_titles(c.done, c.todo)  # B1053: whole, the open card shows it
    except (OSError, SystemExit, AttributeError):
        return []
    try:  # F735: what the runner handles itself never reaches Needs you; an old backlog is cleared the same way
        from agent_runner import outcome_triage
        outcome_triage.settle_backlog(c, files, done)
        files = sorted(c.notes('outcome', 'x').parent.glob('*.json'))
    except Exception:  # noqa: BLE001 - settling never breaks the listing
        pass
    try:  # F818: unpushed commits on the shared branch are the runner's to publish, never a stale card
        from agent_runner import unpushed_main
        closed, hidden = unpushed_main.settle(c, files, done)
        files = [f for f in sorted(c.notes('outcome', 'x').parent.glob('*.json')) if f.stem not in hidden]
    except Exception:  # noqa: BLE001 - settling never breaks the listing
        pass
    out = []
    for f in files:
        tid, r = f.stem, _read(c, f.stem)
        if not r or tid not in done or (r.get('shelved') and not all):
            continue
        at = r.get('at') or 0
        title = check_title(r) if check_only(r) else titles.get(tid, r.get('asked') or tid)  # F746
        out.append((LABEL, item_id(tid), '', summary(r), r.get('link') or '', title,
                    bool(r.get('shelved')), dt.datetime.fromtimestamp(at).strftime('%Y-%m-%d %H:%M') if at else ''))
    hand, rows = _read(c, HAND), by_hand(c, done)
    if rows and (all or not hand.get('shelved')):
        at = max((r.get('at') or 0) for r in (hand.get('items') or {}).values())
        out.append((LABEL, item_id(HAND), '', hand_hint(rows, _tools(c)), '', HAND_TITLE, bool(hand.get('shelved')),
                    dt.datetime.fromtimestamp(at).strftime('%Y-%m-%d %H:%M') if at else ''))
    return out


def _own(oid: str, c) -> str:
    tid = task_of(oid)
    if not tid or not _read(c, tid):
        raise SystemExit(f'{P.PROG}: no task outcome waits here about {oid!r}')
    return tid


def said(c, tid: str, r: dict | None = None) -> str:
    """B941: what the agent said it did: its finished write-up (`run finish`'s line), else `done --did`, else its done
    commit's subject."""
    try:
        from agent_runner.done_writeup import logged_writeup, writeup_file
        f = writeup_file(c, tid)
        text = (f.read_text(encoding='utf-8') if f.exists() else '').strip() or logged_writeup(c, tid)
    except (OSError, AttributeError):
        text = ''
    r = _read(c, tid) if r is None else r
    return ' '.join(said_text(c, tid, r, text).split())


def said_text(c, tid: str, r: dict | None = None, text: str | None = None) -> str:
    """B1086: `said`'s words as written, lines and markdown kept (the report the card renders)."""
    if text is None:
        try:
            from agent_runner.done_writeup import logged_writeup, writeup_file
            f = writeup_file(c, tid)
            text = (f.read_text(encoding='utf-8') if f.exists() else '').strip() or logged_writeup(c, tid)
        except (OSError, AttributeError):
            text = ''
    r = _read(c, tid) if r is None else r
    return (text or r.get('did') or r.get('said') or '').strip()


def card(c, tid: str) -> dict:
    """B941: what the run page's outcome card shows: the headline, the agent's line, the next idea and the
    answers ({} when no outcome waits). F674: the by-hand list's card lists its checks."""
    if tid == HAND:
        rows = by_hand(c)
        if not rows:
            return {}
        groups = hand_groups(rows, _tools(c))  # F747: under device headings, the hint first
        return {'summary': hand_hint(rows, _tools(c)), 'said': '', 'idea': '', 'options': [HAND_ANSWER],
                'checks': [x for d, chs in groups for x in [f'{d}:'] + chs],
                'groups': [{'heading': d, 'checks': chs} for d, chs in groups]}
    r = _read(c, tid)
    if not r:
        return {}
    from agent_runner import outcome_report  # B1086: a short summary on the card, the whole report rendered
    text = said_text(c, tid, r)
    out = {'summary': summary(r), 'said': outcome_report.short(text), 'idea': r.get('idea') or '', 'options': buttons(tid, r)}
    if check_only(r):  # F746
        out['title'] = check_title(r)
    if outcome_report.needs_details(text):
        out['report'] = outcome_report.to_html(text)
    return out


def close(oid: str, c=None, answer: str = '') -> str:
    """Accept as is (or Drop the bug): the item closes, its option-tasks with it. B941: `answer` the journal's next
    idea queues its stored task first. F674: closing the by-hand list clears the landed checks on it."""
    c = c or S.C
    tid = _own(oid, c)
    r = _read(c, tid)
    if tid == HAND:
        landed = {t for t, _, _ in by_hand(c)}
        r['items'] = {t: v for t, v in (r.get('items') or {}).items() if t not in landed}
        _file(c, HAND).write_text(json.dumps(r), encoding='utf-8')
        return f'{oid}: closed; its checks are tried'
    queued = []
    if answer_of(answer) == STILL_BROKEN:  # F776: the bug the person saw is still there: the task comes back
        added = fix(c, tid, r, still_argv(tid, r, answer))
        if not added:
            return f'{oid}: the reopened task could not be queued; the card stays'
        queued = [added]
    elif answer_of(answer) in (FIX_ANSWER, CHECK_TASK):
        added = fix(c, tid, r, check_argv(tid, r) if answer_of(answer) == CHECK_TASK else None)
        if not added:  # the card stays, so the tap is not lost
            return f'{oid}: the fix task could not be queued; the card stays'
        queued = [added]
    elif answer_of(answer) == ANSWERS[1]:
        try:
            from agent_runner import option_tasks
            root = c.notes(option_tasks.DIR, 'x').parent
            queued = option_tasks.queue(r.get('question', ''), ANSWERS[1], root=root, item=item_id(tid))
        except Exception:  # noqa: BLE001 - the item closes whatever the stored options do
            queued = []
    try:
        from agent_runner import option_tasks
        option_tasks.drop(r.get('question', ''), root=c.notes(option_tasks.DIR, 'x').parent, item=item_id(tid))
    except Exception:  # noqa: BLE001 - the item closes whatever the stored options do
        pass
    _file(c, tid).unlink(missing_ok=True)
    if queued and answer_of(answer) == STILL_BROKEN:
        return f'{oid}: closed; still broken, {tid} is back as {queued[0]}'
    if queued and answer_of(answer) == FIX_ANSWER:
        return f'{oid}: closed; the fix {queued[0]} is queued'
    if queued and answer_of(answer) == CHECK_TASK:
        return f'{oid}: closed; the check {queued[0]} is queued'
    if queued:
        return f'{oid}: closed; the next try is queued'
    return f'{oid}: closed (accepted as is, or dropped)'


def fix_text(tid: str, r: dict) -> str:
    """F712: the follow-up fix task's text: what was seen and what to check, from the outcome."""
    seen = summary(r) if r.get('result') else ''
    parts = [f'Finish what {tid} left: the result is still wrong.']  # F720: not 'Fix <title>', which can read 'Fix Fix …'
    if seen:
        parts.append(f'Seen: {seen}.')
    if r.get('did') or r.get('said'):
        parts.append(f'The agent said: {" ".join((r.get("did") or r.get("said")).split())}.')
    checks = [ch for ch in r.get('checks') or [] if ch]
    if checks:
        parts.append('Check: ' + '; '.join(checks) + '.')
    if r.get('idea'):
        parts.append(f'Idea: {r["idea"]}.')
    if r.get('link'):
        parts.append(f'Journal: {r["link"]}.')
    return ' '.join(parts)


def fix_argv(tid: str, r: dict) -> list[str]:
    """F712: `plan add` arguments of the fix task: a bug (B) task after the source task, on its files."""
    out = ['B', fix_text(tid, r), '--after', tid]
    if r.get('files'):
        out += ['--files', ','.join(r['files'])]
    return out


_plan_add = None  # tests swap in a fake `plan add`


def check_argv(tid: str, r: dict) -> list[str]:
    """F746: `plan add` arguments of the task that runs the checks `tid` skipped."""
    checks = '; '.join(ch for ch in r.get('checks') or [] if ch)
    out = ['T', f'Run the checks {tid} skipped: {checks}. Check: {checks}', '--after', tid]
    return out + (['--files', ','.join(r['files'])] if r.get('files') else [])


def fix(c, tid: str, r: dict, argv: list[str] | None = None) -> str:
    """F712: queue the follow-up fix task (F746: or `argv`'s task); its id ('' when refused)."""
    add = _plan_add
    if add is None:
        from agent_runner import option_tasks
        add = option_tasks._plan_add
    try:
        return add(argv or fix_argv(tid, r)) or ''
    except (SystemExit, Exception):  # noqa: BLE001 - the card closes whatever plan add says
        return ''


def shelve(oid: str, on: bool = True, c=None) -> str:
    c = c or S.C
    tid = _own(oid, c)
    r = _read(c, tid)
    r['shelved'] = on
    _file(c, tid).write_text(json.dumps(r), encoding='utf-8')
    return oid


def land(c, tid: str, o: dict, message: str = '') -> None:
    """F720: every task's one-line result (--did, else the commit subject) for the Landed list, buttons or not."""
    did = o.get('did') or re.sub(rf'^\s*{re.escape(tid)}\b[:\s]*', '', (message or '').strip().partition('\n')[0]).strip()
    try:
        c.notes('outcome-landed', f'{tid}.json').write_text(
            json.dumps({'did': did, 'result': o.get('result') or 'fixed', 'at': time.time()}), encoding='utf-8')
    except (OSError, AttributeError):
        pass


def landed_did(c, tid: str) -> str:
    """F720: the one-line result `land` kept for `tid` ('' when none)."""
    try:
        return str(json.loads(c.notes('outcome-landed', f'{tid}.json').read_text(encoding='utf-8')).get('did') or '')
    except (OSError, ValueError, AttributeError):
        return ''


CI = re.compile(r'\bCI\b|github actions|\bworkflow\b|actions run', re.I)


def route_runner_checks(c, tid: str, o: dict) -> tuple[dict, list[str]]:
    """F745: `o` without the --by runner checks the runner handles itself, and what it said about them. A check
    that is CI on GitHub is left to [run] ci_watch after the merge; a check that needs later work goes onto the
    follow-up this `done` files (--filed: noted on the first, else written into --next). Only the rest asks."""
    o, said, left = dict(o), [], []
    from agent_runner import outcome_limits
    banned = outcome_limits.forbidden(c)  # B1143
    filed = list(o.get('filed') or [])
    for ch in o.get('checks') or []:
        if res := outcome_limits.names_forbidden(ch, banned):
            o['by_hand'] = [*(o.get('by_hand') or []), ch]
            said.append(f'by hand, as the project rules forbid {res}: {ch}')
            continue
        if CI.search(ch):
            said.append(f'left to CI after the merge: {ch}')
            continue
        if filed:
            try:
                P.note(filed[0], f'also check what {tid} skipped: {ch}', todo=c.todo)
                said.append(f'moved onto {filed[0]}: {ch}')
                continue
            except (OSError, SystemExit, AttributeError, ValueError, IndexError):
                pass
        elif o.get('next'):
            o['next'] = f'{o["next"]}; also check: {ch}'
            said.append(f'moved onto the next try: {ch}')
            continue
        left.append(ch)
    o['checks'] = left
    if o.get('result') == 'check skipped' and not left:
        o['result'] = 'fixed'
    return o, said


def on_done(c, tid: str, message: str = '', o: dict | None = None) -> str:
    """`done`'s hook: `o` the outcome from its flags (`from_flags`); keep its item when it needs a person, and its
    by-hand checks on the one list; the line to print, '' for fixed. `message` gives only the card's fallback line."""
    o = dict(o or from_flags())
    if named := filed_in(' '.join(x for x in (message, o.get('did') or '', o.get('next') or '') if x), tid):  # F772
        o['filed'] = list(dict.fromkeys(list(o.get('filed') or []) + named))
    title = tid
    try:
        title = plan_concepts.titles(c.done, c.todo, width=200).get(tid, tid)
    except (OSError, SystemExit, AttributeError):
        pass
    if is_release(tid):  # B942: the runner checks the release after the merge; the agent's skip asks nothing
        o, _ = split_release_checks(tid, o)
        try:
            pend_release(c, tid, title)
        except (OSError, SystemExit, AttributeError):
            pass
    if is_bug(tid) and o.get('reproduced') == 'no' and o['result'] in ('fixed', 'check skipped'):  # F648
        o['result'] = NOT_REPRODUCED
    if outcome_limits.is_check_follow_up(title):  # B1142: a check gets one follow-up; skipped again, it goes by hand
        o = outcome_limits.checks_by_hand(o)
    o, routed = route_runner_checks(c, tid, o)  # F745
    land(c, tid, o, message)
    said_hand = '; '.join(routed)
    if o.get('by_hand'):
        try:
            keep_by_hand(c, tid, o['by_hand'], title)
            said_hand = '; '.join(x for x in (said_hand, f'{len(o["by_hand"])} by-hand check(s) go on {item_id(HAND)} once {tid} lands') if x)
        except (OSError, AttributeError):
            pass
    if not needs_person(o):
        if said_hand:
            try:
                c.notes('outcome-history', f'{tid}.json').write_text(
                    json.dumps({**o, 'why': f'its by-hand checks are on the {HAND_TITLE.lower()} list' if o.get('by_hand')
                                else 'its skipped checks are left to CI or a follow-up',
                                'at': time.time()}), encoding='utf-8')
            except (OSError, AttributeError):
                pass
        return said_hand
    why = history_only(c, tid, o)
    if why:
        try:
            c.notes('outcome-history', f'{tid}.json').write_text(
                json.dumps({**o, 'why': why, 'at': time.time()}), encoding='utf-8')
        except (OSError, AttributeError):
            pass
        return '; '.join(x for x in (f'{tid} {summary(o)}: {why}; kept in its history, not under Needs you', said_hand) if x)
    files, link, journal = [], '', ''
    try:
        line = next((l for p in (c.done, c.todo) for l in Path(p).read_text(encoding='utf-8').splitlines()
                     if (m := P.ITEM.match(l)) and m.group(3).rstrip('.') == tid), '')
        files = P.files_on_line(line)
    except (OSError, SystemExit, AttributeError):
        pass
    try:
        from agent_runner.done_writeup import journal_entry
        journal = journal_entry(c, tid)
        if journal and c.journal:
            link = str(c.journal)
    except (OSError, AttributeError):
        pass
    subject = o.get('did') or (message or '').strip().partition('\n')[0]
    subject = re.sub(rf'^\s*{re.escape(tid)}\b[:\s]*', '', subject).strip()
    keep(c, tid, o, title, journal, link, files, said=subject)
    from agent_runner.outcome_triage import left_behind_only
    if left_behind_only(o):  # B1192: settled into its history once it lands, no card
        return '; '.join(x for x in (f'{tid} left behind: {o["leftover"]}; kept in its history once {tid} lands, '
                                     'not under Needs you', said_hand) if x)
    return '; '.join(x for x in (f'{item_id(tid)} lists under Needs you once {tid} lands: {summary(o)}', said_hand) if x)


# --- F648: a bug (B) task whose bug was never reproduced asks the person to confirm the fix (F674: --reproduced no) ---
NOT_REPRODUCED = 'not reproduced'


def is_bug(tid: str) -> bool:
    return bool(re.match(r'B\d', tid or ''))


# --- F776: a person's 'still broken' reply brings the task back, with what they said ---
_STILL = re.compile(r"\b(still (broken|there|happens|wrong|fails|failing|the same)|again|did ?n[o']t (fix|work|help)"
                    r"|not fixed|no change|same bug)\b", re.I)


def still_broken(said: str) -> bool:
    """F776: the person's reply says the fix did not reach them (the button, or words like 'still broken')."""
    s = ' '.join((said or '').split())
    return s.casefold() == STILL_BROKEN.casefold() or bool(_STILL.search(s))


def still_text(tid: str, r: dict, said: str = '') -> str:
    """F776: the reopened task's text: the old task, what the person said, and that its check must explain the miss."""
    title = ' '.join((r.get('title') or '').split())
    parts = [f'Still broken after {tid}{f" ({title})" if title else ""}: the person tried it and the bug is still there.']
    s = ' '.join((said or '').split())
    if s and s.casefold() != STILL_BROKEN.casefold():
        parts.append(f'They said: "{s}".')
    if r.get('did') or r.get('said'):
        parts.append(f'{tid} did: {" ".join((r.get("did") or r.get("said")).split())}.')
    if r.get('link'):
        parts.append(f'Journal: {r["link"]}.')
    parts.append(f'First say why {tid}\'s check missed it, then make a check that fails on the main branch the way '
                 f'the person saw it, on the target they named, and fix it.')
    return ' '.join(parts)


def still_argv(tid: str, r: dict, said: str = '') -> list[str]:
    """F776: `plan add` arguments of the reopened task: a bug (B) task on the old task's files."""
    out = ['B', still_text(tid, r, said), '--pri', 'high']
    return out + (['--files', ','.join(r['files'])] if r.get('files') else [])


# --- B954: a partial with a filed follow-up goes to the task's history ---
def follow_ups(c, tid: str, filed=()) -> list[str]:
    """Tasks filed for what `tid` left undone: the `--filed` ids that are in the plan, and plan items split from `tid`
    (tid + letter) or marked follow-up naming `tid`."""
    lines = []
    for p in (getattr(c, 'todo', None), getattr(c, 'done', None)):
        try:
            lines += Path(p).read_text(encoding='utf-8').splitlines()
        except (OSError, TypeError):
            pass
    ids = {m.group(3).rstrip('.'): l for l in lines if (m := P.ITEM.match(l))}
    out = [i for i in filed or () if i != tid and i in ids]
    for i, l in ids.items():
        if i != tid and (re.fullmatch(re.escape(tid) + r'[a-z]', i) and l.lstrip().startswith('- [ ]')
                         or (re.search(r'follow-?up', l, re.I) and re.search(rf'\b{re.escape(tid)}\b', l.split('**', 2)[-1]))):
            out.append(i)
    return list(dict.fromkeys(out))


def history_only(c, tid: str, o: dict) -> str:
    """Why `tid`'s outcome needs no person ('' when it does): a partial whose undone work has a follow-up task, and no
    skipped runner check. A leftover always asks."""
    if o.get('leftover') or o.get('checks'):
        return ''
    if o.get('result') == 'partial':
        f = follow_ups(c, tid, o.get('filed') or ())
        if f:
            return f'the rest is filed as {", ".join(f)}'
    return ''


from agent_runner.outcome_release import (  # noqa: E402,F401 - C101: moved, re-exported
    RELEASE_EVERY, RELEASE_WAIT, _RELEASE_CHECK, _gh, _pending_file, _ts, check_releases, gh_release, is_release,
    pend_release, release_fix_text, release_tick, split_release_checks)
