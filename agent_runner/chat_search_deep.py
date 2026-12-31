"""F874: "Search deeper" under the Chats search (F873), for a chat whose words are not remembered.

A tap starts one control session (`deep_start`) with what was typed. It gets a list of this project's chats, ended
ones too (title, date, a few kept lines from F873's index and its transcript's path), looks through them by meaning,
reads a whole transcript only for the likely few, and writes up to three picks to an answer file. The Chats search
answer then carries them (`deep_answer`, in `chat_search.search` as 'deep'), and the page shows each as a button
that opens that chat. The session never resumes or writes in a chat by itself. With no good match it writes the one
question it asks the person, and asks it in its own chat.

Files, under <notes>/chat-deep/: <key>.json {q, at, name} (one search started for these words), <key>.chats.json
(the list it reads) and <key>.answer.json {picks: [{name, why}], question} (what it found). A search for the same
words started less than STALE seconds ago and with no answer is not started again, so a double tap starts one.
The search session itself is left out of later searches (its first message starts with DEEP_HEAD), and as a chat
opened with its first message it closes as a one-ask chat does.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time

from agent_runner import state as S
from agent_runner import ui_model as U

DEEP_HEAD = 'Search deeper for a chat of this project.'
STALE = 1800.0  # s: a started search with no answer this old may start again
PICKS = 3
DEEP_MODEL = 'haiku'  # F916: the search session's own model (control_model), the cheapest
KEPT = 240  # characters of each kept line in the list


def _dir():
    d = S.C.notes('chat-deep')
    d.mkdir(parents=True, exist_ok=True)
    return d


def key_of(words: str) -> str:
    """The file key of a search: the folded words' hash."""
    return hashlib.sha1(' '.join(words.casefold().split()).encode()).hexdigest()[:12]


def _read(path) -> dict:
    try:
        got = json.loads(path.read_text(encoding='utf-8'))
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def chat_list() -> list[dict]:
    """Every chat of this project but deep searches: {name, title, at, closed, transcript, first, last}."""
    from agent_runner import chat_search as CS
    out = []
    for n, sid in sorted(CS.chat_numbers().items()):
        path = CS._transcript(sid)
        msgs = CS.said(path) if path else []
        if CS.is_deep(msgs):
            continue
        you = [m for m in msgs if m[1] == 'you']
        says = [m for m in msgs if m[1] == 'say']
        at = msgs[-1][4] if msgs and msgs[-1][4] else 0
        try:
            at = at or (os.stat(path).st_mtime if path else 0)
        except OSError:
            pass
        out.append({'name': f'c{n}', 'title': CS.title_of(n),
                    'date': time.strftime('%Y-%m-%d', time.localtime(at)) if at else '',
                    'closed': not CS._live(n), 'transcript': path or '',
                    'first': CS.around(you[0][2], '')[:KEPT] if you else '',
                    'last': CS.around(says[-1][2], '')[:KEPT] if says else ''})
    return out


def deep_text(words: str, chats_file: str, answer_file: str) -> str:
    """The search session's first message."""
    return (f"{DEEP_HEAD}\n\nThe person is looking for an earlier chat and remembers it as: {words}\n\n"
            f"Every chat of this project, ended ones too, is listed in {chats_file} (JSON: name, title, date, "
            "first and last kept lines, and its transcript's path). Find the chats that fit by meaning, not only "
            "the same words: read the titles and kept lines first, and open a whole transcript only for the likely "
            "few.\n\n"
            f"Then write {answer_file} as JSON: {{\"picks\": [{{\"name\": \"cN\", \"why\": \"one line on why it "
            f"fits\"}}], \"question\": \"\"}} with up to {PICKS} picks, best first. With no good match, write no "
            "picks and put in \"question\" the one question that would narrow it down, and ask it here too.\n"
            "Never resume, open or write in any of those chats yourself: the person opens the one they want. "
            "Reply here with the same picks (title, date, why) in a few lines, and nothing else.")


def deep_start(words: str = '') -> dict:
    """Start the search session for `words`; a second tap while one runs starts none ('already')."""
    words = ' '.join(str(words or '').split())
    if not words:
        return {'ok': False, 'code': 2, 'out': 'Type what you remember of the chat first.', 'argv': []}
    if S.C is None:
        return {'ok': False, 'code': 2, 'out': 'This run has no project to search.', 'argv': []}
    d, k = _dir(), key_of(words)
    mark = d / f'{k}.json'
    got = _read(mark)
    if got and time.time() - float(got.get('at') or 0) < STALE and not (d / f'{k}.answer.json').exists():
        return {'ok': True, 'out': 'A deeper search for these words is already running.', 'already': True,
                'name': got.get('name', ''), 'argv': []}
    for old in (d / f'{k}.answer.json',):
        try:
            old.unlink()
        except OSError:
            pass
    mark.write_text(json.dumps({'q': words, 'at': time.time(), 'name': ''}), encoding='utf-8')
    chats = d / f'{k}.chats.json'
    chats.write_text(json.dumps(chat_list(), ensure_ascii=False, indent=0), encoding='utf-8')
    r = U.new_control(deep_text(words, str(chats), str(d / f'{k}.answer.json')), False)
    if r.get('ok'):
        if r.get('name'):
            mark.write_text(json.dumps({'q': words, 'at': time.time(), 'name': r['name']}), encoding='utf-8')
    else:
        try:
            mark.unlink()
        except OSError:
            pass
    return r


def _find_session(k: str) -> str:
    """The cN of the search session for key `k` when `control --new` did not name it: its first message names its file."""
    from agent_runner import chat_search as CS
    for n, sid in CS.chat_numbers().items():
        path = CS._transcript(sid)
        msgs = CS.said(path) if path else []
        if CS.is_deep(msgs) and f'{k}.answer.json' in msgs[0][2]:
            return f'c{n}'
    return ''


def deep_answer(words: str) -> dict:
    """What the deeper search for `words` has so far: {} when none was started, else {'state': 'running'|'done',
    'name' (the search chat, '' while unknown), 'picks': [{name, title, at, why}], 'question'}."""
    if S.C is None or not words.strip():
        return {}
    d = S.C.notes('chat-deep')
    k = key_of(words)
    mark = _read(d / f'{k}.json')
    if not mark:
        return {}
    ans = d / f'{k}.answer.json'
    out = {'state': 'running', 'name': mark.get('name', '') or _find_session(k), 'picks': [], 'question': ''}
    if not ans.exists():
        if time.time() - float(mark.get('at') or 0) >= STALE:
            out['state'] = 'stale'
        return out
    got = _read(ans)
    from agent_runner import chat_search as CS
    known = CS.chat_numbers()
    for p in (got.get('picks') or [])[:PICKS]:
        if not isinstance(p, dict) or not (m := re.fullmatch(r'c?(\d+)', str(p.get('name') or ''))):
            continue
        n = int(m[1])
        if n not in known:
            continue
        path = CS._transcript(known[n])
        msgs = CS.said(path) if path else []
        at = msgs[-1][4] if msgs and msgs[-1][4] else 0
        try:
            at = at or (os.stat(path).st_mtime if path else 0)
        except OSError:
            pass
        out['picks'].append({'name': f'c{n}', 'title': CS.title_of(n), 'at': at, 'why': str(p.get('why') or '')[:200]})
    out['question'] = str(got.get('question') or '')[:300]
    out['state'] = 'done'
    return out


def own_model(n: int, ask: str = '', resume: bool = False) -> str:
    """F916: control session `n`'s own model, '' for the usual one. A Search deeper session (its first message
    starts with DEEP_HEAD) runs on DEEP_MODEL; kept in <notes>/control<n>.model so a resume keeps it, and removed
    when another new session takes that number."""
    if not n or S.C is None:
        return ''
    f = S.C.notes(f'control{n}.model')
    if resume:
        try:
            return f.read_text(encoding='utf-8').strip()
        except OSError:
            return ''
    if (ask or '').startswith(DEEP_HEAD):
        f.write_text(DEEP_MODEL, encoding='utf-8')
        return DEEP_MODEL
    try:
        f.unlink()
    except OSError:
        pass
    return ''


U.ACTIONS['chat_search_deep'] = deep_start
