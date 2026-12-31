"""F735: the runner settles a landed task's outcome itself; only what truly needs a person reaches Needs you.

- a skipped check the runner can run (--by runner, or a 'by hand' check that names a headless browser, a screenshot,
  a test...) is queued as a check (T) task after the task;
- what a partial or not-possible task left (--next) is queued as the next try, unless a follow-up is already filed,
  which is just linked (its history keeps it);
- a bug never reproduced becomes one plain line on the 'Try these by hand' list (try it: is the bug gone?);
- what is then left for a person: a leftover (state left behind), or a not-possible with nothing to try next.
`settle` runs once per outcome when its task has landed (`outcome.asks`), so an existing backlog is cleared by the
same rule on upgrade, in every project the runner lists.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import time
from pathlib import Path

MACHINE = re.compile(r'headless|screenshot|chromium|chrome|run shot|\bshot\b|browser|\btests?\b|test suite|\bgate\b|'
                     r'ttyd|curl|pytest|playwright|\blint|log file|\blogs?\b|\bgrep\b|harness|\bCI\b', re.I)
PERSON = re.compile(r'phone|iphone|ipad|android|device|hardware|by eye|by hand|real (?:device|phone|hardware)|smart ?watch|\btv\b|\bcar\b|printer|'
                    r'speaker|login|log in|sign in|person|ears?\b|listen|feel', re.I)

_plan_add = None  # tests swap in a fake: argv -> the id added ('' refused)
_host_run = None  # T211: tests swap in a fake ssh: (host, script) -> stdout


# F846: a check on a machine an agent can reach (a NAS, a Mac, a simulator, a VM, a boot option, a wip/ branch to
# land) is the agent's: it tries it with every host it can reach before anything goes to a person.
REACHABLE = re.compile(r'\bNAS\b|nginx|proxy manager|\bmac\b|macos|mac ?mini|macbook|simulator|emulator|\bVM\b|'
                       r'virtual machine|\bqemu\b|\bssh\b|server|\bboot\b|kernel|ipv6\.disable|\bwip/|rate.?limit', re.I)
HANDS = re.compile(r'real (?:device|phone|iphone|hardware)|on the (?:i?phone|ipad)\b|from the (?:i?phone|ipad)\b|'
                   r'imessage|by eye|by hand|\bears?\b|listen|feel|smart ?watch|\btv\b|\bcar\b|printer|speaker', re.I)
SIM = re.compile(r'simulator|emulator', re.I)
# B1320: the Simulator named only as what was already tried or what it cannot do ('tried the simulator',
# 'the simulator has no VoiceOver speech') makes no check an agent can run.
SIM_TRIED = re.compile(r'\b(?:tried|attempted|already)\b[^.;]{0,40}\b(?:simulator|emulator)|'
                       r'\b(?:simulator|emulator)s?\b[^.;]{0,30}\b(?:has no|have no|lacks?|cannot|can\'t|does ?n[o\']t|'
                       r'is not enough|won\'t|no \w+ speech)', re.I)


def reachable(check: str) -> bool:
    """F846: a check an agent runs on a machine it can reach, unless it needs hands or eyes on a real device."""
    t = check or ''
    sim = bool(SIM.search(t)) and not SIM_TRIED.search(t)
    if SIM.search(t) and not sim:
        t = SIM.sub('', t)  # B1320: only the rest of the text counts
        return bool(REACHABLE.search(t)) and not HANDS.search(t) and not re.search(r'i?phone|ipad|\bios\b', t, re.I)
    return bool(REACHABLE.search(t)) and (sim or not HANDS.search(t))


def machine_checkable(check: str) -> bool:
    """A check the runner can run on this machine: it names a machine tool and no device or person, or (F846) it
    runs on a machine an agent can reach."""
    return (bool(MACHINE.search(check or '')) and not PERSON.search(check or '')) or reachable(check)


def check_text(tid: str, title: str, ch: str) -> str:
    """The queued check task's text; F846: a wip/ branch is landed as a task, a reachable host is tried first."""
    if re.search(r'\bwip/', ch or '', re.I):
        return f'Land the code {tid} ({title}) left: {ch}. Check: the code is on the main branch and the gate passes'
    t = f'Run the check {tid} ({title}) skipped: {ch}.'
    if reachable(ch):
        t += (' Try it with every machine you can reach (~/.claude/ACCESS.md, ~/.ssh/config, agent-runner hosts:'
              ' NAS, Mac, simulator, VM); only what needs hands on a real device goes to a person, with why.')
    return f'{t} Check: {ch}'


JARGON = ((r'\bttyd\b', 'terminal'), (r'\bheadless\s+', ''), (r'\bchromium\b', 'the browser'),
          (r'\bTUI\b', 'terminal view'))


def plain(text: str) -> str:
    """A by-hand step in plain words: no task ids in brackets, commit hashes or backticks."""
    t = re.sub(r'\s*\((?:[A-Z]+\d+\w*(?:,\s*)?)+\)', '', str(text or ''))
    t = re.sub(r'\b[0-9a-f]{7,40}\b', '', t)
    t = t.replace('`', '')
    for word, said in JARGON:
        t = re.sub(word, said, t, flags=re.I)
    return ' '.join(t.split()).strip(' ;,')


def _add(c, argv: list[str]) -> str:
    """`plan add argv`: the id added, or an open task it looks the same as; '' when it could not be queued. Only
    into the plan of the runner's own project (`c` is state.C): another project's is queued by its own runner."""
    if _plan_add is not None:
        return _plan_add(argv) or ''
    from agent_runner import state as S
    if c is not S.C:
        return ''
    from agent_runner import plan
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            plan.main(['add', *argv])
    except (SystemExit, Exception):  # noqa: BLE001 - a refusal or a broken plan leaves the item as it was
        pass
    if m := re.search(r'\badded ([A-Z]+\d+\w*)', out.getvalue()):
        return m.group(1)
    m = re.search(r'same work:\s*\n\s*([A-Z]+\d+\w*):', err.getvalue())  # already open: link that one
    return m.group(1) if m else ''


def left_behind_only(o: dict) -> bool:
    """F791: the outcome's only item for a person is something left behind; nothing failed, no check left for the
    runner. B1192: by-hand checks (on their own list) and a next idea (kept in history) do not make it a card."""
    return bool(o.get('leftover')) and str(o.get('result') or 'fixed').lower() == 'fixed' and not o.get('checks')


def _log(msg: str) -> None:
    try:
        from agent_runner import state as S
        S.log(msg)
    except Exception:  # noqa: BLE001 - a log line never stops settling
        pass


def _files(o: dict) -> list[str]:
    return ['--files', ','.join(o['files'])] if o.get('files') else []


# B1320: a next step that waits on an outside event ('Look again if Apple gives keyboards a call') is no task.
OUTSIDE = re.compile(r'\b(?:look|check|try|revisit)\b[^.;]{0,15}\bagain (?:if|when|once|after)\b|'
                     r'\b(?:if|when|once|until)\s+(?:apple|google|microsoft|mozilla|android|ios|the os|upstream|the vendor|'
                     r'the maintainers?)\b', re.I)


def settle(c, tid: str, o: dict, title: str = '') -> dict:
    """`o` with what the runner handles itself taken out of it (queued checks and next tries go into 'filed'), and
    'settled' set; the by-hand steps that truly need a person go on the 'Try these by hand' list."""
    from agent_runner import outcome
    o = dict(o)
    title = plain(title or o.get('asked') or tid)
    filed = list(o.get('filed') or [])
    runner = list(o.get('checks') or [])  # by-hand checks are on the list already (`on_done`): `settle_hand`
    left = []
    for ch in runner:
        got = _add(c, ['T', f'Run the check {tid} ({title}) skipped: {ch}. Check: {ch}', '--after', tid, *_files(o),
                    '--pri', 'low'])
        (filed.append(got) if got else left.append(ch))
    o['checks'] = left
    if o.get('result') == 'check skipped' and not left:
        o['result'] = 'fixed'  # every skipped check is queued: it worked, nothing to decide
    hand = []
    if o.get('result') == outcome.NOT_REPRODUCED:
        hand.append('Try it again and see that the bug is gone: it was never seen on the build')
        o['result'] = 'fixed'
    if o.get('result') in ('partial', 'not possible') and not outcome.follow_ups(c, tid, filed):
        idea = o.get('next') or o.get('idea') or ''
        if idea and o.get('result') == 'not possible' and OUTSIDE.search(idea):
            o['note'] = f'not queued: it waits on something outside the project: {idea}'  # B1320: history only
            o['result'], o['handled'] = 'fixed', True
            _log(f'{tid} ({title}) {o["note"]} (no card)')
            idea = ''
        if idea:
            kind = (re.match(r'[A-Z]+', tid) or [''])[0]
            got = _add(c, [kind if kind in ('B', 'F', 'C', 'T', 'D') else 'F', outcome.next_try(title, tid) + idea,
                        '--after', tid, *_files(o)])
            if got:
                filed.append(got)
    if o.get('result') in ('partial', 'not possible') and (filed or outcome.follow_ups(c, tid, filed)):
        o['result'] = 'fixed'  # what is left is queued or filed: nothing to decide
    o['filed'] = list(dict.fromkeys(filed))
    if left_behind_only(o):  # F791: a cache, an install, a caffeinate that ends: a log line, not a card
        o['left_behind'] = o.pop('leftover')
        o['handled'] = True
        _log(f'{tid} ({title}) left behind: {o["left_behind"]} (handled for you, no card)')
    if hand:
        try:
            got = (outcome._read(c, outcome.HAND).get('items') or {}).get(tid, {}).get('checks') or []
            outcome.keep_by_hand(c, tid, list(dict.fromkeys(got + hand)), title)
        except (OSError, AttributeError):
            pass
    o['by_hand'] = []
    o['settled'] = True
    return o


def settle_hand(c, done: set) -> None:
    """The 'Try these by hand' list: each landed task's checks the runner can run are queued as check tasks and leave
    it; the rest stay, in plain words."""
    from agent_runner import outcome
    r = outcome._read(c, outcome.HAND)
    items = r.get('items') or {}
    changed = resort(c, r, items, done)
    changed = drop_replaced_hand(c, items, done) or changed  # B1278
    changed = tool_pass(c, items, done) or changed  # B1281
    for t, v in list(items.items()):  # F799: a check waiting on a task that has landed since is stale
        fresh = [ch for ch in v.get('checks') or [] if not stale(ch, t, done)]
        if fresh != list(v.get('checks') or []):
            v['checks'] = fresh
            changed = True
            if not fresh:
                del items[t]
                continue
        if t not in done or v.get('settled'):
            continue
        keep = []
        from agent_runner.outcome_limits import is_check_follow_up
        follow_up = is_check_follow_up(v.get('title') or '')  # B1320: B1142's one follow-up limit
        for ch in v.get('checks') or []:
            if machine_checkable(ch) and not follow_up and _add(c, ['T', check_text(t, plain(v.get("title") or t), ch), '--after', t, '--pri', 'low']):
                continue
            keep.append(plain(ch))
        v.update(checks=keep, settled=True)
        if not keep:
            del items[t]
        changed = True
    if r.get('triage') and r['triage'] in done:
        r.pop('triage')  # the triage task landed: the list shows again (and may queue another)
        changed = True
    n = sum(len(v.get('checks') or []) for t, v in items.items() if t in done)
    most = by_hand_max(c)
    if most and n > most and not r.get('triage'):
        half = max(1, most // 2)  # B1320: trimmed to half, so the next check does not start another triage
        got = _add(c, ['T', f'Triage the Try these by hand list: {n} checks, more than [run] by_hand_max ({most}). '
                            'Drop duplicates and stale ones, run what a shared tool here can run, and keep at most '
                            f'{half} for a person. Check: the list holds at most {half} checks', '--pri', 'low'])
        if got:
            r['triage'] = got
            changed = True
    if changed:
        outcome._file(c, outcome.HAND).write_text(json.dumps({**r, 'items': items}), encoding='utf-8')


RESORT = 'B1281'  # F851: the rule the saved list was last re-sorted by; a new rule re-sorts it once more


def needs_hands(check: str, tools: dict | None = None) -> bool:
    """F851: a check only a person can do: hands or eyes on a real device (an iPhone, a TV...), or a login.
    B1281: never one a configured [run.tools] entry can run (an iPhone with an iPhone tool here)."""
    from agent_runner import outcome
    if reachable(check) or (outcome.tool_for(check, tools) and not outcome.TRIED.search(check or '')):
        return False
    return outcome.device_of(check) != outcome.BY_EYE or bool(HANDS.search(check or '')) or bool(PERSON.search(check or ''))


def tool_pass(c, items: dict, done: set) -> bool:
    """B1281: at every settle, each landed task's by-hand check a configured [run.tools] entry can run is queued for an
    agent on that tool (`outcome.by_tool`) and leaves the list; one whose plan add failed stays and is tried again
    next time, one that says what was tried stays with its reason. True when the list changed."""
    from agent_runner import outcome
    tools, changed = outcome._tools(c), False
    if not tools:
        return False
    for t, v in list(items.items()):
        old = list(v.get('checks') or [])
        if t not in done or not any(outcome.tool_for(ch, tools) and not outcome.TRIED.search(ch) for ch in old):
            continue
        left = outcome.by_tool(c, t, plain(v.get('title') or t), old)
        if left != old:
            changed = True
            v['checks'] = left
            if not left:
                del items[t]
    return changed


def resort(c, r: dict, items: dict, done: set) -> bool:
    """F851: once per rule, the saved 'Try these by hand' list (settled before F846) is sorted again: each landed
    task's check an agent can do becomes a queued task and leaves the list; checks that need a person stay.
    True when the list changed."""
    if r.get('resorted') == RESORT:
        return False
    from agent_runner import outcome
    tools = outcome._tools(c)
    for t, v in list(items.items()):
        if t not in done:
            continue
        keep = []
        from agent_runner.outcome_limits import is_check_follow_up
        follow_up = is_check_follow_up(v.get('title') or '')  # B1320: B1142's one follow-up limit
        for ch in v.get('checks') or []:
            if not follow_up and not needs_hands(ch, tools) and _add(c, ['T', check_text(t, plain(v.get('title') or t), ch), '--after', t, '--pri', 'low']):
                continue
            keep.append(ch)
        v['checks'] = keep
        if not keep:
            del items[t]
    r['resorted'] = RESORT
    _log(f'by-hand list re-sorted by the {RESORT} rule')
    return True


WAITS = re.compile(r'\b(?:until|till|after|once|when|waits?|waiting|blocked|lands?|landed|needs?)\b', re.I)


def stale(check: str, tid: str, done: set) -> bool:
    """F799: a by-hand check whose reason waits on another task that is done now ('no APK until F31 lands')."""
    if not WAITS.search(check or ''):
        return False
    return any(i != tid and i in done for i in re.findall(r'\b[A-Z]{1,2}\d+[a-z]?\b', check or ''))


def by_hand_max(c) -> int:
    """F799: [run] by_hand_max, the most by-hand checks shown before one triage task is queued; 0 = no limit."""
    try:
        return max(0, int((c.run or {}).get('by_hand_max', 10)))
    except (AttributeError, TypeError, ValueError):
        return 10


def settle_backlog(c, files, done: set) -> None:
    """Each landed task's outcome file not settled yet: settled now; closed when nothing is left for a person."""
    from agent_runner import outcome
    from agent_runner import state as S
    if _plan_add is None and c is not S.C:
        return  # another project's: its own runner settles it, where its plan can take the queued tasks
    settle_hand(c, done)
    ids = None
    for f in files:
        tid = f.stem
        if tid == outcome.HAND or tid not in done:
            continue
        r = outcome._read(c, tid)
        if not r:
            continue
        ids = _plan_lines(c) if ids is None else ids
        if not r.get('shelved') and _close_covered(c, tid, r, ids):  # B1278: a follow-up covers it
            continue
        if r.get('settled') and r.get('acted'):
            if fold_checks(c, tid, r):
                continue
            if not left_behind_only(r):
                continue
            r = dict(r, left_behind=r.pop('leftover'), handled=True)  # B1192: an old leftover-only card closes
        if not r.get('settled'):
            r = settle(c, tid, r, r.get('asked') or tid)
        r = act(c, tid, r)
        if fold_checks(c, tid, r):
            continue
        if outcome.needs_person(r):
            f.write_text(json.dumps(r), encoding='utf-8')
            continue
        try:
            c.notes('outcome-history', f'{tid}.json').write_text(
                json.dumps({**r, 'why': r.get('note') or 'the runner handled it: ' + (', '.join(r.get('filed') or []) or 'nothing left'),
                            'at': time.time()}), encoding='utf-8')
        except (OSError, AttributeError):
            pass
        outcome.close(outcome.item_id(tid), c)


def _plan_lines(c) -> dict:
    """B1278: each queued, blocked or landed plan item's id and its line."""
    from agent_runner import plan as P
    lines = []
    for p in (getattr(c, 'todo', None), getattr(c, 'done', None)):
        try:
            lines += Path(p).read_text(encoding='utf-8').splitlines()
        except (OSError, TypeError):
            pass
    return {m.group(3).rstrip('.'): l for l in lines if (m := P.ITEM.match(l))}


def covered_by(c, tid: str, ids: dict | None = None) -> str:
    """B1278: the task that takes over `tid`'s work: its next try ('Next try at ... (tid)') or one that says it
    replaces or drops `tid` ("drop B711's own alert"); '' when none. A mere mention of `tid` is not enough."""
    ids = _plan_lines(c) if ids is None else ids
    t = re.escape(tid)
    pats = (rf'Next try at .*\({t}\)', rf'\b(?:drop|dropp\w*|replac\w*|remov\w*|supersed\w*|instead of)\b[^.|;]{{0,40}}?\b{t}\b',
            rf'\b{t}\b[^.|;]{{0,20}}?\b(?:is|was|gets?|now)\s+(?:replaced|dropped|removed|superseded)\b')
    low = tid.lower()
    for i, l in ids.items():
        if i != tid and low in l.lower() and any(re.search(p, l.split('**', 2)[-1], re.I) for p in pats):  # B1352: a line without the id is no match
            return i
    return ''


def _close_covered(c, tid: str, r: dict, ids: dict) -> bool:
    """B1278: close `tid`'s card when a follow-up covers it, with a history note naming the follow-up."""
    from agent_runner import outcome
    by = covered_by(c, tid, ids)
    if not by:
        return False
    try:
        c.notes('outcome-history', f'{tid}.json').write_text(json.dumps(
            {**r, 'why': f'{by} takes it over (its next try, or it replaces or drops it)', 'at': time.time()}),
            encoding='utf-8')
    except (OSError, AttributeError):
        pass
    outcome.close(outcome.item_id(tid), c)
    _log(f'{tid} card closed: {by} covers it')
    return True


def drop_replaced_hand(c, items: dict, done: set) -> bool:
    """B1278: a landed follow-up's by-hand checks replace those of the task it was filed from (its split `tid`+letter,
    its next try, or a task that replaces it). True when the list changed."""
    ids = _plan_lines(c)
    gone = set()
    for u in items:
        if u not in done:
            continue
        for t in items:
            if t != u and (re.fullmatch(re.escape(t) + r'[a-z]', u) or covered_by(c, t, {u: ids.get(u, '')}) == u):
                gone.add(t)
    for t in gone:
        del items[t]
    return bool(gone)


def fold_checks(c, tid: str, r: dict) -> bool:
    """F839: an outcome whose only news is a skipped check goes on the one 'Try these by hand' card, not a card of its
    own; its own card closes (kept in its history). True when folded."""
    from agent_runner import outcome
    if not outcome.check_only(r) or r.get('shelved'):
        return False
    try:
        outcome.keep_by_hand(c, tid, list(r.get('checks') or []), r.get('asked') or tid)
        c.notes('outcome-history', f'{tid}.json').write_text(json.dumps(
            {**r, 'why': 'its skipped checks went on the try-by-hand list', 'at': time.time()}), encoding='utf-8')
        outcome.close(outcome.item_id(tid), c)
    except (OSError, AttributeError, SystemExit):
        return False
    return True


# --- B1147a: an outcome whose blocker an agent can act on is queued again; after 2 tries in a chain it closes ------
AGENT_FIX = re.compile(r'simulator|emulator|iphone|ipad|\bios\b|webkit|webdriveragent|\bwda\b|re-?sign|go-ios|'
                       r'web ?inspector|xcode|serve|tailscale|local (?:https )?(?:source|server)|install(?:ed)? the|'
                       r'build and install|\bipa\b|\bapk\b', re.I)
PERSON_ONLY = re.compile(r'\blog ?in\b|\blogin\b|sign(?:ed)? in|password|\b2fa\b|one-time code|unplug|not plugged|'
                         r'plug (?:it|the|in)|not connected|missing (?:hardware|device)|no (?:such )?device here|'
                         r'\bbuy\b|purchase|\bpay\b|taste|your (?:pick|call|choice)|a person (?:must|has to)|by eye|'
                         r'real[- ]world|in person|physical(?:ly)?|\bmail\b|phone call', re.I)
MAX_TRIES = 2


def tries(tid: str, o: dict) -> int:
    """B1147a: how many tries of the same work this outcome ends: this one plus each earlier task its title names
    ('Next try at Run the check T167 skipped ... (T169)' is the third)."""
    return 1 + len({i for i in re.findall(r'\b[A-Z]{1,2}\d+[a-z]?\b', str(o.get('asked') or '')) if i != tid})


def act(c, tid: str, o: dict) -> dict:
    """B1147a: a partial, not possible or skipped-check outcome that only an agent's next step stands in front of
    (a device the runner has, a Simulator, a setup step) never asks Fix it: the first try is queued again; from the
    second try in a chain it closes with a one-line note in the task's history. A login, missing or unplugged
    hardware, a taste call or a real-world action stays for the person."""
    from agent_runner import outcome
    o = dict(o, acted=True)
    if not outcome.needs_person(o) or o.get('result') == outcome.NOT_REPRODUCED:
        return o
    words = ' '.join(str(o.get(k) or '') for k in ('did', 'next', 'idea', 'leftover', 'said'))
    words += ' ' + ' '.join(o.get('checks') or [])
    title = plain(o.get('asked') or tid)
    if (s := _runner_self(tid, o, words + ' ' + str(o.get('asked') or ''))) is not None:
        return s
    if PERSON_ONLY.search(words):
        return o
    from agent_runner.outcome import tool_for, _tools
    n = tries(tid, o)
    if n < MAX_TRIES:
        if not (AGENT_FIX.search(words) or tool_for(words, _tools(c))):
            return o
        idea = '; '.join([*(o.get('checks') or []), *([o.get('next') or o.get('idea')] if (o.get('next') or o.get('idea')) else [])])
        if not idea:
            return o
        kind = 'T' if o.get('checks') and not o.get('next') else ((re.match(r'[A-Z]+', tid) or [''])[0])
        got = _add(c, [kind if kind in ('B', 'F', 'C', 'T', 'D') else 'F', outcome.next_try(title, tid) + idea
                       + (f'. Check: {o["checks"][0]}' if o.get('checks') else ''), '--after', tid, *_files(o)])
        if not got:
            return o  # could not be queued: the person still sees it
        o['filed'] = list(dict.fromkeys([*(o.get('filed') or []), got]))
        o['note'] = f'queued again as {got} (try {n} of {MAX_TRIES}): {o.get("next") or idea}'
    else:
        o['note'] = (f'closed after {n} tries: {o.get("did") or o.get("result")}'
                     + (f'; left: {o.get("next")}' if o.get('next') else ''))
    if o.get('leftover'):
        o['left_behind'] = o.pop('leftover')
    o.update(result='fixed', checks=[], handled=True)
    _log(f'{tid} ({title}) {o["note"]} (no card)')
    return o


# --- F793: Needs you items that wait on the same cause are one card ----------------------------------------------

# F793 moved to outcome_fold.py; re-exported so callers keep working.
from agent_runner.outcome_fold import FOLD_LABELS, _cause_words, fold_same_cause, folded, same_cause  # noqa: E402,F401


def _runner_self(tid: str, o: dict, words: str) -> dict | None:
    """B1230: an item about agent-runner's own upgrade, restart, version or run log closes with a history note: the
    runner upgrades itself (auto_upgrade) and reads its own log; a version item says when the installed one passed it."""
    from agent_runner import outcome_limits as L
    if not L.runner_self(words):
        return None
    try:
        from agent_runner.watch_upgrade import installed_version
        have = installed_version()
    except Exception:  # noqa: BLE001 - no version: still the runner's own item
        have = None
    behind = []
    if L.version_of(words):  # T211: every known ssh host, not just this machine
        try:
            from agent_runner import hosts as H, project_hosts as ph
            behind = L.hosts_behind(words, L.host_versions(H.known_hosts(ph.load()), _host_run))
        except Exception:  # noqa: BLE001 - no hosts list: this machine alone
            behind = []
    if L.version_passed(words, have) and behind:
        note = (f'closed: agent-runner {have} is installed here; behind {L.version_of(words)} or unreachable: '
                f'{", ".join(behind)} (auto_upgrade upgrades them)')
    elif L.version_passed(words, have):
        note = f'closed: agent-runner {have} is installed, at or past {L.version_of(words)} on every host'
    else:
        note = 'closed: the runner upgrades, restarts and reads its own run log itself (auto_upgrade, [run.checks])'
    o = dict(o, note=note, result='fixed', checks=[], handled=True)
    if o.get('leftover'):
        o['left_behind'] = o.pop('leftover')
    _log(f'{tid} ({plain(o.get("asked") or tid)}) {note} (no card)')
    return o
