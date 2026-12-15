"""B958: a control session's DECIDE under Needs you (a `chat_question.chat_needs` row, named cN) is settled with
the item it is about, and `plan confirm/shelve/drop cN` settles it itself.

- When a plan command settles an item (confirm, approve, change, revise, shelve, drop), the ids it names (a concept
  and its build task alike) are kept with the time (`settle`). A chat's DECIDE that names one of them, by id or by
  its concept page link, and was asked before that, leaves Needs you (`settled_question`).
- `plan confirm cN [answer]` or `plan shelve cN` drops chat cN's listed DECIDE(s) from Needs you (`answer_chat`), where
  `needs` lists them (both read `chat_question.live_needs`); no task item has an id like cN. A confirm's words go to
  the chat as the person's answer."""

from __future__ import annotations

import json
import re
import time

FILE = 'chat-needs-settled.json'
KEEP = 500
CHAT = re.compile(r'^c\d+$')
NAMED = re.compile(r'(?<![\w/-])([A-Z]+\d+[a-z0-9]*)(?![\w])|/concept/([A-Z]+\d+[a-z0-9]*)')
SETTLES = ('confirm', 'approve', 'change', 'revise', 'shelve', 'drop')


def _path(c=None):
    if c is None:
        from agent_runner import state
        c = state.C
    return c.notes(FILE)


def settled_ids(c=None) -> dict[str, float]:
    """{id: when it was settled}; {} when none or unreadable."""
    try:
        got = json.loads(_path(c).read_text(encoding='utf-8'))
    except (OSError, ValueError, AttributeError):
        return {}
    return {str(k): float(v) for k, v in got.items()} if isinstance(got, dict) else {}


def settle(c, ids, at: float = 0.0) -> None:
    """Keep `ids` as settled at `at` (now); nothing with no control session (no chat to ask). Never stops the
    command that settled them."""
    try:
        if not any(c.notes().glob('control*.pid')):
            return
        d = settled_ids(c)
        for i in ids:
            if i:
                d.pop(i, None)
                d[i] = at or time.time()
        _path(c).write_text(json.dumps(dict(list(d.items())[-KEEP:])), encoding='utf-8')
    except (OSError, AttributeError, TypeError):
        pass


def named(question: str) -> set[str]:
    """The item ids `question` names, bare or in a /concept/<ID> link."""
    return {a or b for a, b in NAMED.findall(question or '')}


def settled_question(question: str, at: float = 0.0, c=None) -> bool:
    """`question` names an item settled since `at` (the chat's time; with none, it is not known: never)."""
    if not at or not (ids := named(question)):
        return False
    done = settled_ids(c)
    return any(i in done and done[i] >= at for i in ids) or all_gone(ids, c)


def all_gone(ids, c=None) -> bool:
    """B1026: every id in `ids` has left the plan however it went (ticked in TODO.md, or only in DONE.md); an id
    the plan never had (not a task, e.g. a codec name) or one still open keeps the question."""
    try:
        if c is None:
            from agent_runner import state
            c = state.C
        from agent_runner import plan as P
        box = {t: b for _, b, t, _, _ in P.iter_tasks(P.lines(c.done))}
        box.update({t: b for _, b, t, _, _ in P.iter_tasks(P.lines(c.todo))})
        # B1150: a ticked concept whose build task is still open (waits on the pick) is not gone
        builds = {}
        from agent_runner import option_tasks
        for r in option_tasks._concepts(c.todo, c.done):
            builds.setdefault(r['concept'], []).append(r['build'])
    except (OSError, AttributeError, TypeError):
        return False

    def gone(i):
        return box.get(i) == 'x' and all(box.get(b) == 'x' for b in builds.get(i, ()) if b in box)
    return bool(ids) and all(gone(i) for i in ids)


_GO = re.compile(r'(?:go with|pick|choose|build)\s+(?:option\s+)?([a-h])\b.*', re.I)


def concept_confirmed(question: str, options=None, at: float = 0.0, c=None) -> bool:
    """B1085: `question` is about a filed concept (`option_tasks.concept_about`, by id, link or title) that was
    confirmed: its build item says approved, or the concept or its build task was settled since `at`. Its `options`
    only restate the concept's pick ('A', 'Go with B'); a question with options of its own keeps its card."""
    try:
        from agent_runner import option_tasks
        names = [str(o.get('name', '') if isinstance(o, dict) else o) for o in options or ()]
        picks = [n for n in names if not _GO.fullmatch(re.sub(r'\s*\((?:recommended|rec)\)\s*$', '', n, flags=re.I).strip(' .'))]
        if not option_tasks.concept_pick(picks) or not (r := option_tasks.concept_about(question)):
            return False
    except Exception:  # noqa: BLE001 - no plan: the card stays
        return False
    if r.get('answer'):
        return True
    done = settled_ids(c) if at else {}
    return any(done.get(i, 0) >= at for i in (r['concept'], r['build']) if i in done)


def answer_chat(cmd: str, chat: str, rows=None, said: str = '', send=None) -> str | None:
    """Drop chat `chat`'s listed DECIDE(s) from Needs you for `plan <cmd> cN`; what happened, or None when `chat` is
    no cN or lists none (the command then goes on as for a task). A confirm's `said` is typed into the chat (`send`,
    by default `ui_model_chat.chat_to`) as the answer to its question."""
    if not CHAT.match(chat or ''):
        return None
    from agent_runner import chat_question
    rows = chat_question.live_needs() if rows is None else rows
    mine = [r for r in rows if r.get('chat') == chat]
    if not mine:
        return None
    sent = ''
    if cmd == 'confirm' and said.strip():
        text = chat_question.answered_with(mine[0]['question'], said) if len(mine) == 1 else said
        try:
            if send is None:
                from agent_runner.ui_model_chat import chat_to as send
            r = send(text, chat)
            sent = ', your answer was sent to it' if not isinstance(r, dict) or r.get('ok', True) else ''
        except Exception:  # noqa: BLE001 - the question still leaves Needs you; the answer is said not sent
            sent = ''
        if not sent:
            sent = f'; your answer did not reach it: send it in {chat}'
    for r in mine:
        chat_question.drop_need(chat, r['id'])
    what = {'confirm': 'answered', 'shelve': 'shelved'}.get(cmd, 'settled')
    return f'{chat}: its question {what}{sent}, and it left Needs you'


def filed_concept_settled(question: str, options=None, sid: str = '', at: float = 0.0, c=None) -> bool:
    """F779 (issue #11): `question`, a chat's concept pick ('which concept should be built? [A / B / C]') that names
    no concept by id, link or title, is about the concept its own session `sid` filed (`control_settled.filed`). Once
    every concept that session filed was answered (approved, changed or shelved: its build item says so) or settled
    since `at`, the question is settled with it. Options of its own ('A with all 8 extras') keep the card."""
    if not sid:
        return False
    try:
        from agent_runner import control_settled, option_tasks
        if c is None:
            from agent_runner import state
            c = state.C
        names = [str(o.get('name', '') if isinstance(o, dict) else o) for o in options or ()]
        if not names and 'concept' not in (question or '').casefold():
            return False
        if not option_tasks.concept_pick(names):
            return False
        mine = set(control_settled.filed_ids(c, sid))
        rows = [r for r in option_tasks._concepts(c.todo, c.done) if r['concept'] in mine or r['build'] in mine]
    except Exception:  # noqa: BLE001 - no plan or notes: the card stays
        return False
    if not rows:
        return False
    when = settled_ids(c) if at else {}
    return all(r['answer'] or any(when.get(i, 0) >= at for i in (r['concept'], r['build']) if i in when) for r in rows)


def closed_card(ask: dict | None, at: float = 0.0, sid: str = '', c=None) -> dict | None:
    """F758 (concept K53, option A): a chat's open DECIDE `ask` that was answered elsewhere (Needs you, a plan
    command, a concept approved) as a closed card: {'id', 'question', 'options', 'pick' (the option picked, '' when
    not known), 'at' (when it was settled, 0 when not known)}. None while it is still open. Nothing is sent to the chat."""
    if not ask or not ask.get('question'):
        return None
    q, opts = ask['question'], ask.get('options') or []
    if not (settled_question(q, at, c) or concept_confirmed(q, opts, at, c) or filed_concept_settled(q, opts, sid, at, c)):
        return None
    when = settled_ids(c)
    t = max([when[i] for i in named(q) if i in when] or [0.0])
    pick = ''
    try:
        from agent_runner import option_tasks
        r = option_tasks.concept_about(q)
        said = str((r or {}).get('answer') or '').casefold()
    except Exception:  # noqa: BLE001 - no plan: the pick is not known
        said = ''
    for o in opts:
        n = str(o.get('name', '') if isinstance(o, dict) else o)
        if said and re.sub(r'\s*\((?:recommended|rec)\)\s*$', '', n, flags=re.I).strip().casefold() in said:
            pick = n
            break
    return {'id': ask.get('id', ''), 'question': q, 'options': opts, 'pick': pick, 'at': t}
