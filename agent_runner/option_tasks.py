"""F192d: the tasks each option of a question queues, stored before the question is asked, so one tap on an option
queues its tasks at once, with no reply from Claude.

A control session writes one JSON file per question under the notes' `option-tasks/` (any file name, `.json`):
{"question": <the DECIDE question as written, without its bracket>,
 "options": {<option name>: [[<plan add arguments: KIND, text, --files ..., ...>], ...]}}.
A question is found by its words; an option without tasks sends the answer as before.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

DIR = 'option-tasks'


def _dir(root: Path | None = None) -> Path:
    if root is not None:
        return Path(root)
    from agent_runner import state  # F192d1: the run's config (config.cfg is a function, it has no notes)
    return state.C.notes(DIR, 'x').parent


def _key(question: str) -> str:
    """The question's words, its bracket of options and spacing left out."""
    q = re.sub(r'\s*\[[^\]]*\]\s*$', '', str(question or '').strip())
    return ' '.join(q.split()).casefold()


def _loose(text: str) -> str:
    """B1022: wording with quotes, punctuation, a trailing '(recommended)' and case left out, so a saved question or
    option still matches the one shown when only such details differ."""
    t = re.sub(r'\(\s*recommended\s*\)\s*$', '', _key(text))
    return ' '.join(re.sub(r'[^\w\s]', ' ', t).split())


def _files(question: str, root=None, item: str = '', loose: bool = True) -> list[tuple[Path, dict]]:
    """The files stored for `question`. B1022: those saved for needs item `item` first, whatever their wording; else
    those whose question matches the shown one exactly, else (`loose`) by normalized wording (old files have no item
    id). A file saved for another item is never found by its wording when `item` is given."""
    d, k = _dir(root), _key(question)
    if not (k or item) or not d.is_dir():
        return []
    rows = []
    for p in sorted(d.glob('*.json')):
        try:
            data = json.loads(p.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            rows.append((p, data))
    if item and (out := [r for r in rows if str(r[1].get('item') or '') == item]):
        return out
    if item:
        rows = [r for r in rows if not r[1].get('item')]
    if not k:
        return []
    if out := [r for r in rows if _key(r[1].get('question', '')) == k]:
        return out
    lk = _loose(question) if loose else ''
    return [r for r in rows if lk and _loose(r[1].get('question', '')) == lk]


def stamp(filed, root=None) -> int:
    """B1022: once a chat's DECIDEs are filed, `filed` [(item id, _, question)], write each item id into the files
    stored for its question with none yet, so a tap finds them by the item whatever the wording; how many files."""
    n = 0
    for tid, _a, q in filed:
        for p, data in _files(q, root):
            if not data.get('item'):
                try:
                    p.write_text(json.dumps({**data, 'item': tid}, indent=1))
                    n += 1
                except OSError:
                    pass
    return n


def store(question: str, options: dict, name: str, root=None, item: str = '') -> Path:
    """Write `options` {option: [plan add arguments, ...]} for `question` as file `name`; what was stored for the
    question before is replaced. B1022: `item` the needs item id it answers, when known, which finds it first."""
    for p, _data in _files(question, root, item, loose=False):
        p.unlink(missing_ok=True)
        _claim(p).unlink(missing_ok=True)
    p = _dir(root) / (re.sub(r'[^\w.-]', '-', name) + '.json')
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({'question': question, 'options': options, **({'item': item} if item else {})}, indent=1))
    return p


def stored(question: str, root=None, item: str = '') -> dict[str, list[list[str]]]:
    """{option: its tasks} stored for `question` (of several files, the newest); {} for none, or once queued.
    B1022: an option saved in other wording is named as shown when `question`'s bracket shows it."""
    out: dict = {}
    files = sorted(_files(question, root, item), key=lambda f: f[0].stat().st_mtime)
    for p, data in files[-1:]:
        if data.get('queued') or _claimed(p):
            return {}
        for opt, tasks in (data.get('options') or {}).items():
            if isinstance(tasks, list):
                out[str(opt)] = [[str(a) for a in t] for t in tasks if isinstance(t, list) and t]
    shown = _shown_options(question)
    for o in list(out):
        bare = re.sub(r'\s*\(\s*recommended\s*\)\s*$', '', o, flags=re.I)
        if bare != o and bare not in out:  # B1022: buttons show the name without its '(recommended)'
            out[bare] = out.pop(o)
            o = bare
        same = [s for s in shown if _loose(s) == _loose(o)]
        if same and same[0] != o and same[0] not in out:
            out[same[0]] = out.pop(o)
    return out


def _shown_options(question: str) -> list[str]:
    """B1022: the option names in the question's bracket, '[A (recommended) / B]', as shown on the buttons."""
    m = re.search(r'\[([^\]]*)\]\s*$', str(question or '').strip())
    names = [re.sub(r'\s*\(\s*recommended\s*\)\s*$', '', x.strip(), flags=re.I) for x in m.group(1).split(' / ')] if m else []
    return [n for n in names if n]


def _option(opts: dict, option: str):
    """B1022: `option`'s tasks in `opts`, by its name, else by its normalized wording."""
    if option in opts:
        return opts[option]
    return next((t for o, t in opts.items() if _loose(o) == _loose(option)), None)


def counts(question: str, root=None, item: str = '') -> dict[str, int]:
    """{option: how many tasks it queues}, options with tasks only."""
    return {o: len(t) for o, t in stored(question, root, item).items() if t}


def _plan_add(args: list[str]) -> str:
    """`plan add args`; the id it added ('' when refused). F535: its words are caught, so the id can be named."""
    import contextlib
    import io
    from agent_runner import plan
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        plan.main(['add', *args])
    m = re.search(r'\badded ([A-Z]+\d+\w*)', out.getvalue())
    return m.group(1) if m else ''


# --- F535: the answer a tap queued, told to the session on its next turn, with no turn of its own ------------------

def answered_note(question: str, option: str, ids: list[str]) -> str:
    q = re.sub(r'\s*\[[^\]]*\]\s*$', '', str(question or '').strip())
    return f'Answered "{q}": {option}' + (f', queued {", ".join(i for i in ids if i)}' if any(ids) else '')


def _notes_file(chat: str, root=None) -> Path:
    return _dir(root) / f'{chat}.answered'


def note_answer(chat: str, line: str, root=None) -> None:
    """Keep `line` for chat `chat` until its next message (`take_notes`)."""
    p = _notes_file(chat, root)
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        rows = json.loads(p.read_text())
    except (OSError, ValueError):
        rows = []
    p.write_text(json.dumps([*(rows if isinstance(rows, list) else []), line], ensure_ascii=False))


def take_notes(chat: str, root=None) -> list[str]:
    """The kept lines of chat `chat`, once: they are gone after."""
    p = _notes_file(chat, root)
    try:
        rows = json.loads(p.read_text())
    except (OSError, ValueError):
        return []
    p.unlink(missing_ok=True)
    return [str(r) for r in rows] if isinstance(rows, list) else []


def with_notes(chat: str, text: str, root=None) -> str:
    """`text` with chat `chat`'s kept answers before it, one line each."""
    try:
        notes = take_notes(chat, root) if chat else []
    except Exception:  # noqa: BLE001 - no notes dir: the text as it is
        notes = []
    return '\n'.join(['(' + n + ')' for n in notes] + [text]) if notes else text


def queue(question: str, option: str, root=None, add=_plan_add, item: str = '') -> list[list[str]]:
    """Queue `option`'s tasks of `question` once: each file is claimed first by creating its claim file, which only one
    call can, so a second call (a double tap, at once or later) adds nothing. The tasks queued; [] when none were
    stored, or they were queued already. A task `add` refuses does not stop the rest."""
    tasks = _option(stored(question, root, item), option) or []
    if not tasks:
        return []
    claimed = False
    for p, _data in _files(question, root, item):
        if _claim(p).exists() and not _claimed(p):  # B1008: an earlier question's claim under the same name
            _claim(p).unlink(missing_ok=True)
        try:
            with open(_claim(p), 'x') as f:
                f.write(option)
            claimed = True
        except FileExistsError:
            return []
    if not claimed:
        return []
    for t in tasks:
        add(t)
    return tasks


def queued_already(question: str, root=None, item: str = '') -> bool:
    """B925: True when an option's tasks of `question` were queued with a tap (its newest file claimed): that
    question is answered, though the chat's transcript still ends on it."""
    try:
        files = sorted(_files(question, root, item), key=lambda f: f[0].stat().st_mtime)
    except OSError:
        return False
    return any(data.get('queued') or _claimed(p) for p, data in files[-1:])


def _claim(p: Path) -> Path:
    return p.with_suffix('.queued')


def _claimed(p: Path) -> bool:
    """B1008: file `p`'s tasks were queued: its claim file is there and no older than it. A claim older than the
    file belongs to an earlier question a session stored under the same name, and is no tap of this one."""
    try:
        return _claim(p).stat().st_mtime >= p.stat().st_mtime
    except OSError:
        return False


def drop(question: str, root=None, item: str = '') -> int:
    """Remove what is stored for `question`, once it is answered or replaced; how many files went."""
    n = 0
    for p, _data in _files(question, root, item):
        p.unlink(missing_ok=True)
        _claim(p).unlink(missing_ok=True)
        n += 1
    return n


# --- F613: a chat's DECIDE about a concept already filed goes on that concept's item, not a card of its own --------

_BUILD = re.compile(r'\bconcept (K\d+[a-z0-9]*)\b')
_APPROVED = re.compile(r'approved \(\S*\): (.+?)(?:\s*$|\s+—)|approved as recommended')


def _concepts(todo, done) -> list[dict]:
    """The concepts that have a build task: {'concept', 'build', 'title', 'waits', 'answer'}; open ones first."""
    from agent_runner import plan as P
    out = []
    for path, open_ in ((todo, True), (done, False)):
        try:
            ls = P.lines(path)
        except (OSError, SystemExit):
            continue
        for i, l in enumerate(ls):
            m = P.ITEM.match(l)
            if not (m and l.find('Build the option a person approves on concept') >= 0 and (k := _BUILD.search(l))):
                continue
            blk = ' '.join(x.strip() for x in P._item_block(ls, i))
            title = re.sub(r'^.*?Build the option a person approves on concept \S+ page:\s*', '', l)
            title = re.split(r'\s+\|\s+|\s+—\s+', title)[0].strip(' .*')
            a = _APPROVED.search(blk)
            waits = open_ and m.group(2) == '~' and P.WAIT_OK in blk and not a
            out.append({'concept': k.group(1), 'build': m.group(3).rstrip('.'), 'title': title, 'waits': waits, 'text': blk,
                        'answer': (a.group(1) or '').strip() if a and a.group(1) else ('recommended' if a else '')})
    return out


def concept_about(question: str, todo=None, done=None) -> dict | None:
    """F613: the filed concept `question` is about, by its id (K12) or its whole title in the question's words;
    {'concept', 'build', 'title', 'waits' (its item still asks under Needs you), 'answer' (once answered)}, else None."""
    from agent_runner import plan as P
    try:
        todo, done = P.ensure(todo, done)
    except (SystemExit, OSError):
        return None
    q = _key(question)
    ids = set(re.findall(r'\bk\d+[a-z0-9]*\b', q))
    rows = _concepts(todo, done)
    for r in rows:
        if r['concept'].casefold() in ids:
            return r
    for r in rows:
        t = ' '.join(r['title'].split()).casefold()
        if len(t.split()) >= 3 and t in q:
            return r
    return None


_PICK = re.compile(r'(?:option\s+)?[a-h]|yes|no|approve|go|go with it|build it')


def concept_pick(options) -> bool:
    """B1030: `options` ([{'name'}] or names) only restate a concept's own pick (A / Option B / Yes), or there are none:
    the concept's item asks it. Any other option (\'A with all 8 extras\') makes it a question of its own."""
    for o in options or ():
        n = re.sub(r'\s*\((?:recommended|rec)\)\s*$', '', str(o.get('name', '') if isinstance(o, dict) else o), flags=re.I)
        if not _PICK.fullmatch(n.strip(' .').casefold()):
            return False
    return True


def concept_asks(chat: str, asks: list, todo=None, done=None, add_note=None, root=None) -> tuple[list, list[str]]:
    """F613: of a chat's questions to file, `asks` [(ask, question)], those about no filed concept, and the ids of the
    concept items the rest went to. One whose concept waits is noted on its build item (its Needs you item) instead
    of filed apart; one whose concept was answered files nothing, and the chat hears that answer on its next turn."""
    from agent_runner import plan as P
    note = add_note or (lambda tid, text: P.note(tid, text, todo=todo))
    keep, went = [], []
    for a, x in asks:
        r = concept_about(x, todo, done)
        m = re.search(r'\[([^\]]*)\]', x)
        if r and m and not concept_pick(m.group(1).split(' / ')):
            r = None  # B1030: a question of its own, not the concept's pick: filed as its own item
        if not r:
            keep.append((a, x))
        elif r['waits']:
            line = f'a chat asked about this concept: "{x}"'
            if P.one_line(line) not in r['text']:  # asked once is noted once, however often the run looks
                note(r['build'], line)
            went.append(r['build'])
        else:
            went.append(r['concept'])  # answered: settled by that answer, nothing to file
            try:
                told = _dir(root) / f'{chat}.concepts'
                seen = told.read_text().splitlines() if told.exists() else []
                if _key(x) in seen:
                    continue  # told once already
                told.parent.mkdir(parents=True, exist_ok=True)
                told.write_text('\n'.join([*seen, _key(x)]))
                note_answer(chat, answered_note(x, r['answer'] or 'answered', []) + f' (concept {r["concept"]})', root)
            except OSError:
                pass
    return keep, went


def concept_filing(n: int, have: list, asks: list) -> tuple[list, list]:
    """F613: `control.file_control_ask`'s (have, asks) of control session `n`, those asks about a filed concept
    (`concept_asks`) moved to `have` as their concept items. Its notes on TODO.md are committed under the merge lock;
    with the lock busy, nothing is filed this look (no asks), so the next look tries again."""
    from agent_runner import state
    if not any(concept_about(x) for _a, x in asks):
        return have, asks
    if not state.MERGE.acquire(blocking=False):
        return [], []
    try:
        rel = state.plan_rel('TODO.md')
        keep, went = concept_asks(f'c{n}', asks, todo=state.ROOT / rel)
        if went and (state.C.plan_external or state.git('status', '--porcelain', '--', rel).stdout.strip()):
            state.commit_plan(f'Plan: {", ".join(went)}, control {n} asked about its concept', rel)
        return [*have, *went], keep
    finally:
        state.MERGE.release()
