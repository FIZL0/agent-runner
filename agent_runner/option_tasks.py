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
    """{option: how many tasks it queues}, options with tasks only. B1159: an option with a task `plan add` would
    refuse (`flagged`) is left out, so its button is not offered as if it would queue."""
    bad = flagged(question, root, item)
    return {o: len(t) for o, t in stored(question, root, item).items() if t and o not in bad}


def task_problem(args: list[str]) -> str:
    """B1159: why `plan add args` would be refused for its kind ('' when the kind is fine)."""
    if not args or not str(args[0]).strip():
        return 'no kind of task given'
    try:
        from agent_runner import plan
        why = plan.check_kind(plan.kind_letter(str(args[0])))
    except Exception:  # noqa: BLE001 - no plan to check against: let plan add decide
        return ''
    return f'{args[0]!r} is not a kind of task' if why else ''


def flagged(question: str, root=None, item: str = '') -> dict[str, str]:
    """B1159: {option: why} for options whose stored tasks name a kind that is not a task kind."""
    out = {}
    for o, tasks in stored(question, root, item).items():
        why = next((w for w in (task_problem(t) for t in tasks) if w), '')
        if why:
            out[o] = why
    return out


# B1159: why each task the last `queue` call tried was refused ('' entries never kept)
REFUSED: list[str] = []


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

def answered_note(question: str, option: str, ids: list[str], refused: list[str] | None = None) -> str:
    q = re.sub(r'\s*\[[^\]]*\]\s*$', '', str(question or '').strip())
    # B1124: worded as context only, so the session does not take it for a new instruction
    queued = f', queued {", ".join(i for i in ids if i)}' if any(ids) else ''
    refused = list(REFUSED if refused is None else refused)
    if refused:  # B1159: a refused task is said, not lost without a word
        return (f'The person tapped "{option}" for "{q}"{queued}, but {len(refused)} of its tasks were NOT queued: '
                f'{"; ".join(refused)}. File them again with a valid plan add, or tell the person.')
    return (f'Background, no reply or action needed: the person tapped "{option}" for "{q}"{queued}. '
            'Do not act on this; wait for their next message.')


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
    # B1159: collect each add's result; a refused task is kept in REFUSED (for `answered_note`) and left out of what
    # is returned, so a tap that queued nothing is not taken for settled
    REFUSED.clear()
    done = []
    for t in tasks:
        why = task_problem(t)
        res = '' if why else add(t)
        if why or res == '':
            REFUSED.append(f'{" ".join(t)[:80]} ({why or "plan add refused it"})')
        else:
            done.append(t)
    if not done:  # B1159: nothing queued: the question stays open, not settled by a claim
        for p, _data in _files(question, root, item):
            _claim(p).unlink(missing_ok=True)
    return done


def queued_already(question: str, root=None, item: str = '') -> bool:
    """B925: True when an option's tasks of `question` were queued with a tap (its newest file claimed): that
    question is answered, though the chat's transcript still ends on it."""
    try:
        files = sorted(_files(question, root, item), key=lambda f: f[0].stat().st_mtime)
    except OSError:
        return False
    if files:
        return any(data.get('queued') or _claimed(p) for p, data in files[-1:])
    return _key(question) in _answered(root)  # B1274: its file was swept; the answer is remembered apart


ANSWERED = 'answered.txt'  # B1274: one answered question's key per line, kept once its option file is dropped


def _answered(root=None) -> set[str]:
    try:
        return {x for x in (_dir(root) / ANSWERED).read_text(encoding='utf-8').splitlines() if x}
    except OSError:
        return set()


def _remember_answered(question: str, root=None) -> None:
    k = _key(question)
    if not k or k in _answered(root):
        return
    try:
        with open(_dir(root) / ANSWERED, 'a', encoding='utf-8') as f:
            f.write(k + '\n')
    except OSError:
        pass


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
    for p, data in _files(question, root, item):
        if data.get('queued') or _claimed(p):
            _remember_answered(data.get('question') or question, root)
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
    for r in rows:  # B1059: by its concept page link
        if _linked(question, r):
            return r
    for r in rows:
        t = ' '.join(r['title'].split()).casefold()
        if len(t.split()) >= 3 and t in q:
            return r
    return None


_PAGE = re.compile(r'/concept/([\w.-]+)')


def _linked(question: str, r: dict) -> bool:
    """B1059: `question` carries concept `r`'s page link (/concept/<its id or page name>)."""
    return any(f'/concept/{p}'.casefold() in r['text'].casefold() or p.casefold() == r['concept'].casefold()
               for p in _PAGE.findall(str(question or '')))


_PICK = re.compile(r'(?:option\s+)?[a-h](?:\s*[:—–-]\s.*)?|yes|no|approve|go|go with it|build it')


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
        if r and m and not _linked(x, r) and not concept_pick(m.group(1).split(' / ')):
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



_FOLLOW = re.compile(r'Control session \d+ asked the person: "(.*?)" Carry on')


def concept_followups(todo=None, done=None) -> list[tuple[str, str]]:
    """B1059: [(follow-up id, concept id)]: the open follow-ups a control session filed for a question about a concept
    answered since (as `concept_asks` would now let it ride on the concept): that answer settles them."""
    from agent_runner import plan as P
    try:
        todo, done = P.ensure(todo, done)
        ls = P.lines(todo)
    except (SystemExit, OSError):
        return []
    out = []
    for l in ls:
        m, f = P.ITEM.match(l), _FOLLOW.search(l)
        if not (m and f and not m.group(1) and m.group(2) != 'x'):
            continue
        r = concept_about(q := f.group(1), todo, done)
        b = re.search(r'\[([^\]]*)\]', q)
        if r and r['answer'] and not r['waits'] and (not b or _linked(q, r) or concept_pick(b.group(1).split(' / '))):
            out.append((m.group(3).rstrip('.'), r['concept']))
    return out


def settle_followups(todo=None, done=None, commit=None) -> list[str]:
    """B1059: close the `concept_followups` as settled by their concept's answer; `commit(msg)` commits the plan."""
    from agent_runner.plan_drop import drop
    ids = []
    for tid, k in concept_followups(todo, done):
        try:
            drop(tid, f'settled: its question is about concept {k}, answered on its page', todo=todo, done=done, by='')
            ids.append(tid)
        except (SystemExit, OSError):
            continue
    if ids and commit:
        commit(f'Plan: {", ".join(ids)} settled by their concept\'s answer')
    return ids


def settle_now() -> list[str]:
    """B1059: `settle_followups` on the run's plan under the merge lock (busy: the next look tries again)."""
    from agent_runner import state
    todo, done = state.C.todo, state.C.done  # the run's own plan, never the one the working directory finds
    if not concept_followups(todo, done) or not state.MERGE.acquire(blocking=False):
        return []
    try:
        rel = state.plan_rel('TODO.md')
        if not state.C.plan_external and state.git('status', '--porcelain', '--', rel).stdout.strip():
            return []  # somebody mid-edit: the next look settles them
        return settle_followups(todo, done, commit=lambda msg: state.commit_plan(msg, rel, state.plan_rel('DONE.md')))
    except Exception as e:  # noqa: BLE001 — settling is a tidy-up; it never stops close_controls
        state.log(f'B1059: settling concept follow-ups failed: {e}')
        return []
    finally:
        state.MERGE.release()


# --- F802: `plan ask`: a DECIDE's option tasks checked as `plan add` would check them, then stored -----------------

ASK_USAGE = ('plan ask "QUESTION [A / B]" --option NAME KIND "text" --files a,b [--after ID] [--force] '
             '[--option NAME KIND …] [--project DIR] [--item ID] [--replace NAME]\n'
             '(it asks the person by itself, under Needs you: no matching DECIDE line is needed; '
             '--replace NAME rewords the ask stored as NAME, never delete its file)\n'
             '(--option again with the same NAME adds a second task to that option)')


def add_problem(args: list[str]) -> str:
    """Why `plan add args` would refuse this task in the plan of the folder this runs for ('' when it would add)."""
    from agent_runner import plan
    if not args or not str(args[0]).strip():
        return 'no kind of task given'
    kind = plan.kind_letter(str(args[0]))
    if why := plan.check_kind(kind):
        return why.removeprefix(f'{plan.PROG}: ')
    if kind == plan.RELEASE:
        return 'a release is not an option task; file it with `plan add V` once the answer comes'
    try:
        text, _where, keyed, _pri, force = plan.add_args(list(args[1:]))
    except SystemExit as e:
        return str(e).removeprefix(f'{plan.PROG}: ')
    if not text.strip():
        return 'no text: give the task its text after the kind'
    line = text + keyed
    if why := plan._needs_wrong(line):
        return f'not added: {why}'
    f = plan.fields(line)
    if not {'files', 'test'} & set(f):
        return 'no `--files a,dir/**` (or `--test name`): name the files the task will change'
    todo, done = plan.ensure()
    known = {tid for p in (todo, done) for _, _, tid, _, _ in plan.iter_tasks(plan.lines(p))}
    for a in f.get('after', []):
        if a not in (plan.ALL, plan.LAST) and re.fullmatch(r'[A-Z]+\d+\w*', a) and a not in known:
            return f'--after {a}: no task {a} in this plan'
    if twin := plan.same_task(line, todo, done):
        return f'{twin} is this task, word for word, and not done: `plan note {twin} TEXT` instead of a new task'
    fam = kind if re.search(r'\d', kind) else None
    same = [s for s in plan.similar(line, todo) if not (fam and s.split(':')[0].startswith(fam))]
    if same and not force:
        return ('already open, and may be the same work:\n  ' + '\n  '.join(same)
                + '\nlet the option `plan note` that task instead, or add --force to this task if it is different work')
    return ''


def _ask_args(argv: list[str]):
    """(question, {option: [task args, …]}, project, item, name) from `plan ask`'s words; SystemExit with why."""
    question, project, item, name = '', '', '', ''
    options: dict[str, list[list[str]]] = {}
    cur: list[str] | None = None
    k = 0
    while k < len(argv):
        w = argv[k]
        if w in ('--project', '--item', '--name', '--option'):  # none is a `plan add` flag: taken anywhere
            if k + 1 >= len(argv):
                raise SystemExit(f'{w} needs a value')
            v = argv[k + 1]
            if w == '--option':
                cur = []
                options.setdefault(v.strip(), []).append(cur)
            elif w == '--project':
                project = v
            elif w == '--item':
                item = v
            else:
                name = v
            k += 2
            continue
        if cur is not None:
            cur.append(w)
        elif not question:
            question = w
        else:
            raise SystemExit(f'stray argument {w!r} before the first --option')
        k += 1
    if not question.strip():
        raise SystemExit('no question given')
    if not options:
        raise SystemExit('no --option given: each option that queues work names its tasks')
    if empty := [o for o, ts in options.items() if not o or any(not t for t in ts)]:
        raise SystemExit(f'--option {empty[0]!r} has no task after it (an option with no task needs no --option)')
    return question, options, project, item, name


def ask_command(argv: list[str]) -> int:
    """F802: `plan ask`: check every option task as `plan add` would; refuse at once, storing nothing, when one would
    be refused; else store them (`store`) so a tap on the option queues them."""
    import os
    import sys
    argv, replace = list(argv), ''
    if '--replace' in argv:  # B1220: reword a stored ask in place, never by deleting its file
        k = argv.index('--replace')
        if k + 1 >= len(argv):
            print(f'plan ask: --replace needs the NAME it printed\n{ASK_USAGE}', file=sys.stderr)
            return 2
        replace = re.sub(r'\.json$', '', argv[k + 1])
        del argv[k:k + 2]
    try:
        question, options, project, item, name = _ask_args(argv)
    except SystemExit as e:
        print(f'plan ask: {e}\n{ASK_USAGE}', file=sys.stderr)
        return 2
    from agent_runner import ask_rules, chat_question  # F840a; B1336
    if why := ask_rules.refusal('plan ask', ask_rules.headline_problems(ask_rules.headline(question)) +
                                ask_rules.option_problems(list(options)) +
                                [w for w in [chat_question.vague(ask_rules.headline(question))] if w],  # B1336
                                'Nothing stored'):
        print(why, file=sys.stderr)
        return 3
    old = os.environ.get('AGENT_RUNNER_REPO')
    if project:
        if not Path(project).expanduser().is_dir():
            print(f'plan ask: --project {project}: no such folder', file=sys.stderr)
            return 2
        os.environ['AGENT_RUNNER_REPO'] = str(Path(project).expanduser().resolve())
    try:
        bad = [f'option {o!r}, task {" ".join(t)[:70]!r}: {why}'
               for o, ts in options.items() for t in ts if (why := add_problem(t))]
        if bad:
            print('plan ask: nothing stored; fix these and ask again:\n' + '\n'.join(bad), file=sys.stderr)
            return 3
        from agent_runner import plan
        tasks = {o: [[plan.kind_letter(t[0]), *t[1:]] for t in ts] for o, ts in options.items()}
        from agent_runner.config import cfg
        d = cfg().notes(DIR, 'x').parent
        if replace:
            old_file = d / (re.sub(r'[^\w.-]', '-', replace) + '.json')
            if not old_file.is_file():
                print(f'plan ask: --replace {replace}: no ask stored by that name in {d}', file=sys.stderr)
                return 2
            old_file.unlink()
            _claim(old_file).unlink(missing_ok=True)
        p = store(question, tasks, name or replace or _key(question)[:60] or 'question', d, item)
    finally:
        if project:
            if old is None:
                os.environ.pop('AGENT_RUNNER_REPO', None)
            else:
                os.environ['AGENT_RUNNER_REPO'] = old
    n = sum(len(ts) for ts in tasks.values())
    print(f'{"replaced" if replace else "stored"} {n} option task{"s" * (n != 1)} for {len(tasks)} option{"s" * (len(tasks) != 1)}: {p}')
    print(f'asked as {p.stem}: it shows under Needs you once your turn ends, whatever words you end on; '
          f'to reword it, `plan ask --replace {p.stem} …`')
    return 0
