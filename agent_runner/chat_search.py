"""F873: the Chats search: which chats of this project, ended ones too, match words.

A chat is control session N with a kept session id (`controlN.pid`, else `controlN.sid`, which stays after it ends).
What is searched: its title and what the person and the agent said in its transcript (no tool steps, no tool output,
no thinking). Case never matters, every character stands for itself, and several words must all be in the chat, in
any order. Best first: chats whose title holds every word, then the rest; newest first among equals.

Each transcript is read once and again only when its size or time changed (`_READ`), so an answer over a project's
whole chat history stays fast. Reads only: opening an ended chat resumes it the way the page already does.
"""
from __future__ import annotations

import json
import os
import re

from agent_runner import state as S

MAX_HITS = 60  # chats in one answer; the rest are counted
LINE = 120  # characters of the line around a match

# transcript path -> (size, mtime, [(entry id, kind, text, folded text, at)])
_READ: dict[str, tuple[int, float, list]] = {}


def chat_numbers() -> dict[int, str]:
    """{N: its session id} of every chat this project kept a session id for."""
    out: dict[int, str] = {}
    notes = S.C.notes()
    for f in notes.glob('control*.sid'):
        if (m := re.fullmatch(r'control(\d+)\.sid', f.name)):
            try:
                if sid := f.read_text(encoding='utf-8').strip():
                    out[int(m[1])] = sid
            except OSError:
                pass
    for f in notes.glob('control*.pid'):  # it follows a /clear: the newer conversation
        if (m := re.fullmatch(r'control(\d+)\.pid', f.name)):
            try:
                if sid := f.read_text(encoding='utf-8').strip().partition(' ')[2].strip():
                    out[int(m[1])] = sid
            except OSError:
                pass
    return out


def title_of(n: int) -> str:
    """Chat N's name as the list shows it: the person's own, else the runner's without "<repo> · N · "."""
    try:
        name = str(json.loads(S.C.notes(f'control{n}.name').read_text(encoding='utf-8')).get('name') or '')
    except (OSError, ValueError, AttributeError):
        name = ''
    if name:
        return name
    try:
        given = S.C.notes(f'control{n}.title').read_text(encoding='utf-8').strip()
    except OSError:
        given = ''
    parts = given.split(' · ', 2)
    return parts[2] if len(parts) == 3 else f'Chat {n}'


def _transcript(sid: str) -> str:
    try:
        from agent_runner.slots import transcript
        return transcript(sid) or ''
    except Exception:  # noqa: BLE001 - no backend here
        return ''


def said(path: str) -> list:
    """What the person and the agent said in transcript `path`: [(id, kind, text, folded, at)], oldest first;
    read again only when the file's size or time changed."""
    try:
        st = os.stat(path)
    except OSError:
        return []
    if (got := _READ.get(path)) and got[:2] == (st.st_size, st.st_mtime):
        return got[2]
    from agent_runner.ui_model_chat import feed_entries
    rows = []
    try:
        with open(path, 'rb') as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return []
    out = [(e.get('id', ''), e['kind'], e['text'], e['text'].casefold(), e.get('at', 0))
           for e in feed_entries(rows) if e['kind'] in ('you', 'say')]
    _READ[path] = (st.st_size, st.st_mtime, out)
    return out


def around(text: str, word: str) -> str:
    """One line of `text` around the first `word` (folded) in it, cut to LINE characters."""
    flat = ' '.join(text.split())
    at = flat.casefold().find(word) if word else -1
    if at < 0 or len(flat) <= LINE:
        return flat[:LINE] + ('…' if len(flat) > LINE else '')
    start = max(0, at - LINE // 3)
    end = start + LINE
    return ('…' if start else '') + flat[start:end] + ('…' if end < len(flat) else '')


def _live(n: int) -> bool:
    try:
        from agent_runner.web_session import session_live
        return session_live(f'c{n}')
    except Exception:  # noqa: BLE001
        return False


def search(query: str) -> dict:
    """{'ok', 'q', 'hits': [{'name' (cN), 'title', 'at' (epoch s of its last words), 'line', 'id' (the message's
    entry id, '' for a title hit), 'closed'}], 'more': hits left out}."""
    out: dict = {'ok': True, 'q': query, 'hits': [], 'more': 0}
    words = query.casefold().split()
    if not words:
        return out
    if S.C is None:
        return {'ok': False, 'q': query, 'out': 'This run has no project to search.'}
    found = []
    for n, sid in chat_numbers().items():
        title = title_of(n)
        ft = title.casefold()
        path = _transcript(sid)
        msgs = said(path) if path else []
        if is_deep(msgs):  # F874: a Search deeper session is never a hit
            continue
        when = max((m[4] for m in msgs[-1:] if m[4]), default=0.0)  # its last words, else the file's time
        try:
            when = when or (os.stat(path).st_mtime if path else 0.0)
        except OSError:
            pass
        if not all(w in ft or any(w in m[3] for m in msgs) for w in words):
            continue
        in_title = all(w in ft for w in words)
        best, score = None, 0
        for m in reversed(msgs):  # the newest message with the most of the words
            k = sum(w in m[3] for w in words)
            if k > score:
                best, score = m, k
                if k == len(words):
                    break
        hit = {'name': f'c{n}', 'title': title, 'at': when, 'closed': not _live(n), 'id': '', 'line': ''}
        if best:
            first = next(w for w in words if w in best[3])
            hit |= {'id': best[0], 'line': around(best[2], first), 'kind': best[1]}
        elif msgs:
            hit['line'] = around(msgs[-1][2], '')
        found.append((0 if in_title else 1, -when, -n, hit))
    found.sort(key=lambda x: x[:3])
    out['hits'] = [h for *_, h in found[:MAX_HITS]]
    out['more'] = max(0, len(found) - MAX_HITS)
    try:  # F874: what a Search deeper for these words found so far
        from agent_runner.chat_search_deep import deep_answer
        out['deep'] = deep_answer(query)
    except Exception:  # noqa: BLE001
        out['deep'] = {}
    return out


def is_deep(msgs: list) -> bool:
    """F874: whether a chat (its `said` rows) is a Search deeper session: its first message starts with DEEP_HEAD."""
    from agent_runner.chat_search_deep import DEEP_HEAD
    return bool(msgs) and msgs[0][1] == 'you' and msgs[0][2].lstrip().startswith(DEEP_HEAD)
