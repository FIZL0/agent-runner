"""F570: a task's outcome on `done`, so a task that ends partial, not possible or with a skipped check does not close
silently as done.

The agent says it with a `result:` line (fixed / partial / not possible / check skipped: <check>) and, for state it
left behind (a device keeps an experiment build), a `leftover:` line, in the done commit message or as
`done --result ... --leftover ...`. Any result other than fixed, each unmet check and any leftover keep
<notes>/outcome/ID.json; once the task lands Needs you lists the item `outcome-ID` (label OUTCOME): what the task
asked, the journal's first lines and where the journal is, and three answers stored as option-tasks (`option_tasks`):
Accept as is / Queue the journal's next idea / Drop the bug. `plan confirm outcome-ID` closes it; `plan shelve` hides it.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
from pathlib import Path

from agent_runner import plan as P
from agent_runner import state as S

LABEL = 'OUTCOME'
PREFIX = 'outcome-'
RESULTS = ('fixed', 'partial', 'not possible', 'check skipped')
ANSWERS = ('Accept as is', "Queue the journal's next idea", 'Drop the bug')
EXCERPT = 6


def item_id(tid: str) -> str:
    return PREFIX + tid


def task_of(oid: str) -> str:
    tid = oid[len(PREFIX):] if (oid or '').startswith(PREFIX) else ''
    return tid if re.fullmatch(r'\w[\w.-]*', tid) else ''


def _lines(message: str, key: str) -> list[str]:
    return [m.group(1).strip() for l in (message or '').splitlines()
            if (m := re.match(rf'\s*{key}\s*:\s*(.+)$', l, re.I)) and m.group(1).strip()]


def parse(message: str = '', result: str | None = None, leftover: str | None = None) -> dict:
    """{'result', 'checks' (unmet checks), 'leftover'} from the commit message's lines, `result`/`leftover` first.
    No result line at all reads as fixed."""
    results = [result] if result else _lines(message, 'result')
    left = [leftover] if leftover else _lines(message, 'leftover')
    out, checks = 'fixed', []
    for r in results:
        r = ' '.join(r.split())
        low = r.lower()
        if low.startswith('check skipped'):
            checks.append(r.split(':', 1)[1].strip() if ':' in r else '')
            out = out if out != 'fixed' else 'check skipped'
        elif low != 'fixed':
            out = r if out in ('fixed', 'check skipped') else out
    return {'result': out, 'checks': [c for c in checks if c] or ([''] if out == 'check skipped' else []),
            'leftover': '; '.join(' '.join(l.split()) for l in left)}


def needs_person(o: dict) -> bool:
    return bool(o.get('result', 'fixed').lower() != 'fixed' or o.get('checks') or o.get('leftover'))


def next_idea(journal: str) -> str:
    """The journal's next idea: a 'Next: ...' line, else the first item under a heading that says next."""
    lines = (journal or '').splitlines()
    for i, l in enumerate(lines):
        if m := re.match(r'\s*[-*]?\s*\**next(?: idea| step| try)?\**\s*:\s*\**\s*(.+)$', l, re.I):
            return m.group(1).strip()
        if re.match(r'\s*(#+|\*\*)\s*next\b', l, re.I):
            for n in lines[i + 1:]:
                if n.strip():
                    return re.sub(r'^\s*[-*\d.]+\s*', '', n).strip()
    return ''


def _file(c, tid: str) -> Path:
    return c.notes('outcome', f'{tid}.json')


def question(tid: str, title: str, o: dict) -> str:
    what = o['result'] if o['result'] != 'check skipped' else 'with a check skipped'
    if o['result'] == 'not reproduced':  # F648
        return f'{title} ({tid}) landed, but its bug was never reproduced: try it, is the bug gone?'
    return f'{title} ({tid}) ended {what}: what next?'


def summary(o: dict) -> str:
    parts = [] if o['result'] in ('fixed', 'check skipped', 'not reproduced') else [f'Ended {o["result"]}']
    if o['result'] == 'not reproduced':  # F648
        parts.append('bug never reproduced: try the fix')
    parts += [f'check skipped: {c}' if c else 'a check skipped' for c in o.get('checks') or []]
    if o.get('leftover'):
        parts.append(f'left behind: {o["leftover"]}')
    s = '; '.join(parts)
    return s[:1].upper() + s[1:]


def keep(c, tid: str, o: dict, title: str = '', journal: str = '', link: str = '', files=(),
         store_options=None, said: str = '') -> Path | None:
    """`done`: keep task `tid`'s outcome item when it needs a person, with its option-tasks; None when it does not."""
    if not needs_person(o):
        return None
    title = title or tid
    excerpt = [l for l in (journal or '').splitlines() if l.strip()][:EXCERPT]
    idea = next_idea(journal)
    kind = re.match(r'[A-Z]+', tid)
    kind = kind.group(0) if kind and kind.group(0) in ('B', 'F', 'C', 'T', 'D') else 'B'
    text = f'Next try at {title} ({tid}): ' + (idea or f'another way, after it ended {o["result"]}')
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
                             'at': time.time(), 'shelved': False}), encoding='utf-8')
    return f


def _store(q, options, name):
    from agent_runner import option_tasks
    return option_tasks.store(q, options, name)


def _read(c, tid: str) -> dict:
    try:
        d = json.loads(_file(c, tid).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def detail(c, tid: str) -> str:
    """What the item says in full: what the task asked, its outcome, the journal's first lines and link."""
    r = _read(c, tid)
    if not r:
        return ''
    out = [f'Asked: {r.get("asked") or tid}', summary(r)]
    if r.get('journal'):
        out += ['Journal:'] + [f'  {l}' for l in r['journal']]
    if r.get('link'):
        out.append(f'Journal: {r["link"]}')
    out.append(f'{r.get("question", "")} [{" / ".join(ANSWERS)}]')
    return '\n'.join(out)


def asks(c=None, all: bool = False) -> list[tuple]:
    """The landed outcome items as Needs you items, in `ready.asks`'s shape."""
    c = c or S.C
    release_tick(c)
    try:
        files = sorted(c.notes('outcome', 'x').parent.glob('*.json'))
        if not files:
            return []
        from agent_runner.ready import _ticked
        done, titles = _ticked(c), P.titles(c.done, c.todo, width=200)
    except (OSError, SystemExit, AttributeError):
        return []
    out = []
    for f in files:
        tid, r = f.stem, _read(c, f.stem)
        if not r or tid not in done or (r.get('shelved') and not all):
            continue
        at = r.get('at') or 0
        out.append((LABEL, item_id(tid), '', summary(r), r.get('link') or '', titles.get(tid, r.get('asked') or tid),
                    bool(r.get('shelved')), dt.datetime.fromtimestamp(at).strftime('%Y-%m-%d %H:%M') if at else ''))
    return out


def _own(oid: str, c) -> str:
    tid = task_of(oid)
    if not tid or not _read(c, tid):
        raise SystemExit(f'{P.PROG}: no task outcome waits here about {oid!r}')
    return tid


def said(c, tid: str, r: dict | None = None) -> str:
    """B941: what the agent said it did: its finished write-up (`run finish`'s line), else its done commit's subject."""
    try:
        from agent_runner.done_writeup import logged_writeup, writeup_file
        f = writeup_file(c, tid)
        text = (f.read_text(encoding='utf-8') if f.exists() else '').strip() or logged_writeup(c, tid)
    except (OSError, AttributeError):
        text = ''
    r = _read(c, tid) if r is None else r
    return ' '.join((text or r.get('said') or '').split())


def card(c, tid: str) -> dict:
    """B941: what the run page's outcome card shows: the headline, the agent's line, the journal's next idea and the
    answers ({} when no outcome waits)."""
    r = _read(c, tid)
    if not r:
        return {}
    return {'summary': summary(r), 'said': said(c, tid, r), 'idea': r.get('idea') or '', 'options': list(ANSWERS)}


def close(oid: str, c=None, answer: str = '') -> str:
    """Accept as is (or Drop the bug): the item closes, its option-tasks with it. B941: `answer` the journal's next
    idea queues its stored task first."""
    c = c or S.C
    tid = _own(oid, c)
    r = _read(c, tid)
    queued = []
    if answer.strip().casefold() == ANSWERS[1].casefold():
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
    if queued:
        return f'{oid}: closed; the next try is queued'
    return f'{oid}: closed (accepted as is, or dropped)'


def shelve(oid: str, on: bool = True, c=None) -> str:
    c = c or S.C
    tid = _own(oid, c)
    r = _read(c, tid)
    r['shelved'] = on
    _file(c, tid).write_text(json.dumps(r), encoding='utf-8')
    return oid


def on_done(c, tid: str, message: str, result: str | None = None, leftover: str | None = None) -> str:
    """`done`'s hook: read the outcome, keep its item when it needs a person; the line to print, '' for fixed."""
    o = parse(message, result, leftover)
    if is_release(tid):  # B942: the runner checks the release after the merge; the agent's skip asks nothing
        o, _ = split_release_checks(tid, o)
        try:
            pend_release(c, tid, P.titles(c.done, c.todo, width=200).get(tid, tid))
        except (OSError, SystemExit, AttributeError):
            pass
    if is_bug(tid) and o['result'] in ('fixed', 'check skipped'):  # F648: a bug fix never shown failing first asks
        try:
            from agent_runner.done_writeup import journal_entry
            jr = journal_entry(c, tid)
        except (OSError, AttributeError):
            jr = ''
        if not_reproduced(message, jr):
            o['result'] = NOT_REPRODUCED
    if not needs_person(o):
        return ''
    why = history_only(c, tid, o, message)
    if why:
        try:
            c.notes('outcome-history', f'{tid}.json').write_text(
                json.dumps({**o, 'why': why, 'at': time.time()}), encoding='utf-8')
        except (OSError, AttributeError):
            pass
        return f'{tid} {summary(o)}: {why}; kept in its history, not under Needs you'
    title, files, link, journal = tid, [], '', ''
    try:
        title = P.titles(c.done, c.todo, width=200).get(tid, tid)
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
    subject = (message or '').strip().partition('\n')[0]
    subject = re.sub(rf'^\s*{re.escape(tid)}\b[:\s]*', '', subject).strip()
    keep(c, tid, o, title, journal, link, files, said=subject)
    return f'{item_id(tid)} lists under Needs you once {tid} lands: {summary(o)}'


# --- F648: a bug (B) task whose bug was never reproduced asks the person to confirm the fix ---
NOT_REPRODUCED = 'not reproduced'
_NOT_REPRO = re.compile(r"\b(?:not|never|couldn'?t|could not|cannot|can'?t|did not|didn'?t|unable to|failed to)"
                        r"\s+(?:be\s+|get\s+(?:it\s+)?to\s+)?reproduc(?:e|ed|ing)\b"
                        r"|\bno\s+(?:repro(?:duction)?|before/after)\b", re.I)


def is_bug(tid: str) -> bool:
    return bool(re.match(r'B\d', tid or ''))


def not_reproduced(message: str = '', journal: str = '') -> bool:
    """The agent says the bug was never shown failing: a `reproduced: no` line or `result: not reproduced` in the
    done message, or a journal line such as 'I did not reproduce it' / 'No before/after shot pair'."""
    if any(re.match(r'(no|not|false|never)\b', v, re.I) for v in _lines(message, 'reproduced')):
        return True
    for line in (journal or '').splitlines():  # 'cannot reproduce after the fix' is the proof, not a miss
        if _NOT_REPRO.search(line) and not re.search(r'\b(after|with) the fix\b|\bany ?more\b|\bfixed\b', line, re.I):
            return True
    return False


# --- B954: a partial with a filed follow-up, or a skipped by-hand device check, goes to the task's history ---
_BY_HAND = re.compile(r'by hand|on (?:a|the|my) (?:real )?(?:device|phone)|iphone|ipad|android|physical device', re.I)
_TID = re.compile(r'\b[A-Z]{1,2}\d+[a-z]?\b')


def follow_ups(c, tid: str, message: str = '') -> list[str]:
    """Tasks filed for what `tid` left undone: ids on the done message's 'filed'/'follow-up' lines that are in the
    plan, and plan items split from `tid` (tid + letter) or marked follow-up naming `tid`."""
    lines = []
    for p in (getattr(c, 'todo', None), getattr(c, 'done', None)):
        try:
            lines += Path(p).read_text(encoding='utf-8').splitlines()
        except (OSError, TypeError):
            pass
    ids = {m.group(3).rstrip('.'): l for l in lines if (m := P.ITEM.match(l))}
    out = []
    for l in (message or '').splitlines():
        if re.search(r'filed|follow-?up', l, re.I):
            out += [i for i in _TID.findall(l) if i != tid and i in ids]
    for i, l in ids.items():
        if i != tid and (re.fullmatch(re.escape(tid) + r'[a-z]', i) and l.lstrip().startswith('- [ ]')
                         or (re.search(r'follow-?up', l, re.I) and re.search(rf'\b{re.escape(tid)}\b', l.split('**', 2)[-1]))):
            out.append(i)
    return list(dict.fromkeys(out))


def history_only(c, tid: str, o: dict, message: str = '') -> str:
    """Why `tid`'s outcome needs no person ('' when it does): its undone work has a follow-up task, or every skipped
    check is a by-hand device check. A leftover always asks."""
    if o.get('leftover'):
        return ''
    checks = [x for x in o.get('checks') or [] if x]
    hand = bool(checks) and all(_BY_HAND.search(x) for x in checks) and len(checks) == len(o.get('checks') or [])
    if o.get('result') == 'check skipped':
        return 'the skipped check is a by-hand device check' if hand else ''
    if checks and not hand:
        return ''
    if o.get('result') == 'partial':
        f = follow_ups(c, tid, message)
        if f:
            return f'the rest is filed as {", ".join(f)}'
        miss = _lines(message, 'missing')
        return f'missing: {miss[0]}' if miss else ''
    return ''


# --- B942: a release (V) task's post-merge check is the runner's, not a skipped check ---
RELEASE_WAIT = 2 * 3600  # how long after the release task lands the release may take to show up
_RELEASE_CHECK = re.compile(r'release (workflow|view)|gh release|release tag|the release$', re.I)


def is_release(tid: str) -> bool:
    return bool(re.match(r'V\d', tid or ''))


def _pending_file(c, tid: str) -> Path:
    return c.notes('outcome-release', f'{tid}.json')


def split_release_checks(tid: str, o: dict) -> tuple[dict, list[str]]:
    """A V task's skipped checks about the release itself (workflow, tag, gh release view) come out of `o`: the runner
    checks them after the merge. Returns (the outcome left, the release checks taken out)."""
    if not is_release(tid):
        return o, []
    rel = [ch for ch in o.get('checks') or [] if ch and _RELEASE_CHECK.search(ch)]
    if not rel:
        return o, []
    left = [ch for ch in o['checks'] if ch not in rel]
    res = o['result'] if o['result'] != 'check skipped' or left else 'fixed'
    return {**o, 'checks': left, 'result': res}, rel


def _gh(args: list[str], cwd=None) -> str:
    import subprocess
    try:
        p = subprocess.run(['gh', *args], capture_output=True, text=True, timeout=60, cwd=cwd)
        return p.stdout if p.returncode == 0 else ''
    except (OSError, subprocess.SubprocessError):
        return ''


def _ts(s: str) -> float:
    try:
        return dt.datetime.fromisoformat((s or '').replace('Z', '+00:00')).timestamp()
    except ValueError:
        return 0.0


def gh_release(since: float, cwd=None) -> tuple[str, str]:
    """('ok', '') when a GitHub release was published since `since`; ('failed', <log>) when a workflow run started
    since then failed; else ('pending', '')."""
    try:
        rel = json.loads(_gh(['release', 'view', '--json', 'publishedAt'], cwd) or '{}')
    except ValueError:
        rel = {}
    if _ts(rel.get('publishedAt', '')) >= since - 300:
        return 'ok', ''
    try:
        runs = json.loads(_gh(['run', 'list', '--limit', '10', '--json', 'databaseId,conclusion,createdAt,name'], cwd)
                          or '[]')
    except ValueError:
        runs = []
    for r in runs:
        if _ts(r.get('createdAt', '')) >= since - 300 and r.get('conclusion') in ('failure', 'startup_failure') \
                and re.search(r'release|publish', r.get('name') or '', re.I):
            log = _gh(['run', 'view', str(r.get('databaseId')), '--log-failed'], cwd)
            return 'failed', f'{r.get("name", "workflow")} failed:\n' + log[-4000:]
    return 'pending', ''


def release_fix_text(tid: str, title: str, log: str) -> str:
    first = next((l.strip() for l in (log or '').splitlines()[1:] if 'error' in l.lower()), '')
    why = (log or '').splitlines()[0] if log else 'no release appeared after the merge'
    return (f'Fix the release of {title} ({tid}): {why}' + (f' ({first[:200]})' if first else '')
            + '. Read the workflow\'s failure log (gh run view --log-failed), fix it and publish the release.')


def check_releases(c, now: float | None = None, released=gh_release, add=None) -> list[str]:
    """B942, after a V task lands: a release that exists clears its pending check, nothing filed; a failed release
    workflow, or no release after RELEASE_WAIT, queues a B task to fix it with the failure log. Returns the ids queued."""
    now = time.time() if now is None else now
    if add is None:
        from agent_runner.option_tasks import _plan_add as add
    try:
        files = sorted(c.notes('outcome-release', 'x').parent.glob('*.json'))
        if not files:
            return []
        from agent_runner.ready import _ticked
        done = _ticked(c)
    except (OSError, SystemExit, AttributeError):
        return []
    filed = []
    for f in files:
        tid = f.stem
        if tid not in done:
            continue
        try:
            r = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            f.unlink(missing_ok=True)
            continue
        landed = r.setdefault('landed', now)
        state, log = released(r.get('at') or landed)
        if state == 'ok':
            f.unlink(missing_ok=True)
            continue
        if state != 'failed' and now - landed < RELEASE_WAIT:
            f.write_text(json.dumps(r), encoding='utf-8')
            continue
        text = release_fix_text(tid, r.get('title') or tid, log)
        if log:
            log_file = c.notes('outcome-release', f'{tid}.log')
            log_file.write_text(log, encoding='utf-8')
            text += f' Log: {log_file}'
        new = add(['B', text, '--pri', 'high', '--force'])
        f.unlink(missing_ok=True)
        filed.append(new or tid)
    return filed


def pend_release(c, tid: str, title: str = '') -> Path:
    """`done` of a V task: the runner checks its release once it lands (`check_releases`)."""
    f = _pending_file(c, tid)
    f.write_text(json.dumps({'at': time.time(), 'title': title or tid}), encoding='utf-8')
    return f


RELEASE_EVERY = 300


def release_tick(c) -> None:
    """Needs you's listing runs `check_releases` at most every RELEASE_EVERY seconds, and only with a release pending."""
    try:
        d = c.notes('outcome-release', 'x').parent
        if not any(d.glob('*.json')):
            return
        stamp = d / '.checked'
        if stamp.exists() and time.time() - stamp.stat().st_mtime < RELEASE_EVERY:
            return
        stamp.touch()
        check_releases(c)
    except Exception:  # noqa: BLE001 - a release check never breaks the listing
        pass
