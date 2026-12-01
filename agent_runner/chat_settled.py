"""B958: a control session's DECIDE under Needs you (a `chat_question.chat_needs` row, named cN) is settled with
the item it is about, and `plan confirm/shelve/drop cN` settles it itself.

- When a plan command settles an item (confirm, approve, change, revise, shelve, drop), the ids it names (a concept
  and its build task alike) are kept with the time (`settle`). A chat's DECIDE that names one of them, by id or by
  its concept page link, and was asked before that, leaves Needs you (`settled_question`).
- `plan confirm cN`, `plan shelve cN` or `plan drop cN` drops chat cN's listed DECIDE(s) from Needs you (`answer_chat`),
  where `needs` lists them; no task item has an id like cN."""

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
    """Keep `ids` as settled at `at` (now). Never stops the command that settled them."""
    try:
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
    """`question` names an item settled since `at` (the chat's time; 0: whenever)."""
    if not (ids := named(question)):
        return False
    done = settled_ids(c)
    return any(i in done and done[i] >= at for i in ids)


def answer_chat(cmd: str, chat: str, rows=None) -> str | None:
    """Drop chat `chat`'s listed DECIDE(s) from Needs you for `plan <cmd> cN`; what happened, or None when `chat` is
    no cN or lists none (the command then goes on as for a task)."""
    if not CHAT.match(chat or ''):
        return None
    from agent_runner import chat_question
    rows = chat_question.live_needs() if rows is None else rows
    mine = [r for r in rows if r.get('chat') == chat]
    if not mine:
        return None
    for r in mine:
        chat_question.drop_need(chat, r['id'])
    what = {'confirm': 'answered', 'shelve': 'shelved', 'drop': 'dropped'}.get(cmd, 'settled')
    return f'{chat}: its question {what}, and it left Needs you'
