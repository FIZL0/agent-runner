"""F192a: the question a chat waits on, for the question card. B1076: the option-tasks file the chat wrote asks it
(`file_asks`); a reply's words are read for a question only when its turn wrote no such file and it ends on DECIDE
lines with options (B1157).

`ask_of` words a file's question as its DECIDE item under Needs you, so the card and Needs you ask the same words."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from agent_runner import plan_question
from agent_runner import need_detail
from agent_runner.settled_elsewhere import settled as settled_elsewhere
from agent_runner.plan_question import cut_question, decide_question


def ask_of(text: str, uuid: str = '', bare: bool = False) -> dict | None:
    """The question Claude's message `text` ends on: {'id' (its transcript entry's `uuid`, else one made of its
    words, as cut before B840: one filed then keeps its id), 'question', 'options': [{'name', 'rec'}], the recommended first}.
    None when it ends on no DECIDE line, or on one with no options (a malformed bracket is part of the question, as in Needs you);
    B832: `bare`, one with no options is that question with `options` [] (Home's Needs you lists it)."""
    q = decide_question(text)
    rel = []  # B1182: a bare run-page path '/concept/K55' after the bracket: that filed concept
    if q and (m := re.search(r'(?:\s+/concept/K\d+[a-z0-9]*[.,;)]*)+\s*$', q)):
        rel = re.findall(r'/concept/(K\d+[a-z0-9]*)', m[0])
        q = q[:m.start()]
    options, question = need_detail.decide_options('', q, f'DECIDE: {q}') if q else ([], '')
    if not options and not (bare and q):
        return None
    links = re.findall(r'https?://\S+', (q or '')[q.rfind(']') + 1:] if q and ']' in q else '')
    question = re.sub(r'(?:\s+https?://\S+)+\s*$', '', question)  # the links after the bracket
    if plain := [u.rstrip('.,;)') for u in links if not _options_page(u.rstrip('.,;)'))]:
        links = [u for u in links if _options_page(u.rstrip('.,;)'))]  # B1041: a plain web link is no options page
        plain_link = plain[0]
    else:
        plain_link = ''
    out = {'id': uuid or hashlib.sha256(cut_question(q).encode('utf-8')).hexdigest()[:16], 'question': question, 'options': options}
    if links:  # F582: the options page the question is about (a concept's page), linked on its card
        out['page'] = links[0].rstrip('.,;)')
        try:  # the run's own copy of that page (publish-page's), framed on the card as in Needs you
            from agent_runner.ui_model import decide_frame
            if frame := decide_frame({'label': 'DECIDE', 'url': out['page']}) or _concept_frame(out['page'], q or ''):
                out['frame'] = frame
            elif kid := _fetched_copy(out['page'], q or ''):
                out['frame'] = f'concept/{kid}'  # B1056: no copy anywhere: the page fetched once and kept as it
            else:
                _log_no_copy(out['page'])
        except ImportError:  # no run state: the link alone
            pass
    elif rel:  # B1182: its frame when the run keeps the concept's copy; its run-page address either way
        from agent_runner.ui_model import concept_copy
        out['page'], out['concept'] = f'/concept/{rel[0]}', rel[0]
        if concept_copy(rel[0]):
            out['frame'] = f'concept/{rel[0]}'
    else:  # F582: no link, but it names a concept (K task) whose page the run has: that page, framed
        from agent_runner.ui_model import concept_copy
        if k := next((k for k in re.findall(r'\bK\d+[a-z0-9]*\b', q or '') if concept_copy(k)), ''):
            out['frame'] = f'concept/{k}'
        elif page := next(((k, u) for k in re.findall(r'\bK\d+[a-z0-9]*\b', q or '') if (u := filed_page(k))), None):
            out['page'], out['concept'] = page[1], page[0]  # B1010: no local copy, so its filed page, linked
    if (k := out.get('frame', '')[len('concept/'):]) and re.fullmatch(r'K\d+\w*', k):
        out['concept'] = k  # F582: a tap on an option approves that concept's item too (`ui_model_need.concept_pick`)
    if plain_link and not out.get('page'):
        out['link'] = plain_link  # B1041: a plain web link, linked as a plain link on its card
    return with_context([out], text)[0]  # B1336


def _options_page(url: str) -> bool:
    """B1041: link `url` is a published options page (`ui_model.options_page`), or one the run keeps a copy of."""
    try:
        from agent_runner.ui_model import decide_frame, options_page
    except ImportError:  # no run state: only the shape of the link
        return bool(re.search(r'^https://claude\.ai/|/concept/[A-Za-z]+\d', url))
    return options_page(url) or options_page(url, decide_frame({'label': 'DECIDE', 'url': url}))


def _concept_frame(url: str, q: str) -> str:
    """B1044a: a link with no matching copy: the copy of the concept filed with that page (its plan line's
    'concept page: URL', any form of the same artifact link), else of a K id the question names; '' for none."""
    from agent_runner.ui_model import concept_copy
    from agent_runner.ui_model_concept import page_key
    from agent_runner import plan as P, state as S
    try:
        c = getattr(S, 'C', None)  # the run's own plan; none outside a run: no plan read (P.ensure would exit)
        text = ''.join(Path(f).read_text(encoding='utf-8') for f in P.ensure(c.todo, c.done)) if c else ''
    except (SystemExit, OSError):
        text = ''
    filed = [m[1] for m in re.finditer(r'^- \[.\] \*\*(K\d+[a-z0-9]*)\*\*.*?concept page: (https?://\S+)', text, re.M)
             if page_key(m[2].rstrip('.,;)')) == page_key(url)]
    k = next((k for k in filed + re.findall(r'\bK\d+[a-z0-9]*\b', q) if concept_copy(k)), '')
    return f'concept/{k}' if k else ''


def _fetched_copy(url: str, q: str) -> str:
    """B1056: fetch the options page `url` once and save it as the local copy of the K id the question names; that
    id, or '' for no K id, a failed fetch or no run here."""
    try:
        from agent_runner import page_copy, state as S
        if not getattr(S, 'C', None):
            return ''
        return page_copy.fetch_copy(url, next(iter(re.findall(r'\bK\d+[a-z0-9]*\b', q)), ''))
    except (Exception, SystemExit):  # noqa: BLE001 - a fetch never breaks the card
        return ''


_LOGGED: set[str] = set()


def _log_no_copy(url: str) -> None:
    """B1044a: run.log says, once per link and run, that a question's options page has no local copy to frame."""
    try:
        from agent_runner import state as S
        key = f"{S.C.notes('run.log')} {url}" if getattr(S, 'C', None) else ''
        if key and key not in _LOGGED:
            _LOGGED.add(key)
            S.log(f'question page {url}: no local copy to frame; its card links it')
    except (Exception, SystemExit):  # noqa: BLE001 - logging never breaks the card (no run here: S.C exits)
        pass


def filed_page(kid: str) -> str:
    """B1010: the page concept `kid` was filed with (its plan line's 'concept page: URL'), else ''."""
    from agent_runner import plan as P, state as S
    try:
        c = getattr(S, 'C', None)  # the run's own plan, not the folder this runs in
        todo, done = P.ensure(c.todo, c.done) if c else P.ensure()
        text = ''.join(Path(f).read_text(encoding='utf-8') for f in (todo, done))
    except (SystemExit, OSError):
        return ''
    m = re.search(rf'^- \[.\] \*\*{re.escape(kid)}\*\*.*?concept page: (https?://\S+)', text, re.M)
    return m[1].rstrip('.,;)') if m else ''


def needs(sid: str) -> dict[str, str]:
    """F192a3: {question id: the item that still asks it under Needs you (shelved too), '' once it does not} of the
    questions of session `sid` the run filed there. An item answered once, or that asks something else by now, is not that question's.
    With a plan that does not read, every item waits: `ui_model.question_answer` looks again."""
    from agent_runner import control_settled, plan as P, state
    if not (filed := control_settled.filed_questions(state.C, sid)):
        return {}
    try:
        waits = {a[1]: a[3] for a in P.asks(state.C.todo, all=True) if a[0] == 'DECIDE'}
        again = {t for t in filed if t in waits and ' — your answer (' in ' '.join(x.strip() for x in P.section(state.C.todo, t))}
    except (SystemExit, OSError):
        waits = {t: q['what'] for t, q in filed.items()}
        again = set()
    out: dict[str, str] = {}
    for tid, q in filed.items():
        out[q['id']] = out.get(q['id']) or (tid if waits.get(tid) == q['what'] and tid not in again else '')
    return out


def need_of(chat: str, ask_id: str, sid: str) -> str:
    """The item question `ask_id` of `chat` (c6) waits as; '' for none. `sid`: its session, '' once it closed (filing
    the question ends it): then the sessions that had its number."""
    from agent_runner import control_settled as Z, state
    sids = [sid] if sid else [d.get('sid', '') for f in Z.folder(state.C).glob('*.filed')
                              if f'c{(d := Z.read_json(f, {})).get("n")}' == chat]
    return next((t for s in sids if (t := needs(s).get(ask_id))), '')


def joined(ask: dict | None, sid: str) -> dict:
    """F192a3: what /live says of `ask` (`ask` of session `sid`): 'ask' with 'need', the item it is under Needs you, and
    None once that was answered there; 'answered', the ids of the session's questions that were."""
    ids = needs(sid)
    if ask and ask['id'] in ids:
        ask = {**ask, 'need': ids[ask['id']]} if ids[ask['id']] else None
    return {'ask': ask, 'answered': [i for i, tid in ids.items() if not tid]}


# F430: how a message about the question (Chat about this) begins, as 024-questionchat.logic.js words it
ABOUT, NOT = 'About your question “', '” (not my answer): '
PASTE = re.compile(r'<pasted_content[^>]*>\n?(.*?)</pasted_content[^>]*>\n?', re.S)  # Claude Code wraps a paste (each message typed in is one) in it


def is_about(text) -> bool:
    """Are the words `text` of one message about the question, not its answer? Of several pastes in one message, each
    must be; words that begin so with no paste around them are one message, whatever follows."""
    def one(t: str) -> bool:
        return t.startswith(ABOUT) and NOT in t
    if not isinstance(text, str):
        return False
    if one(text.lstrip()):
        return True
    parts = [t.strip() for t in PASTE.split(text) if t.strip()]
    return bool(parts) and all(map(one, parts))


def _about(d: dict) -> bool:
    """`is_about` of a person's transcript entry; an image in it changes nothing."""
    c = (d.get('message') or {}).get('content')
    texts = [c] if isinstance(c, str) else [x.get('text') for x in c or () if isinstance(x, dict) and x.get('type') == 'text']
    texts = [t for t in texts if isinstance(t, str) and t.strip() and not t.startswith('[Image')]
    return bool(texts) and all(map(is_about, texts))


def ask(rows, bare: bool = False) -> dict | None:
    """The question transcript entries `rows` leave open: B1076, the last one an option-tasks file the chat wrote asks
    (`file_asks`); no words of a reply, a DECIDE line included, are read for one. None when the person has answered
    since, or Claude's turn goes on. `bare` as `ask_of`."""
    asks = file_asks(rows, bare)
    return asks[-1] if asks else None


def _option_file(x: dict) -> dict | None:
    """B1061: the option-tasks JSON a Write/Edit tool call `x` wrote, from its content or else the file on disk."""
    inp = x.get('input') or {}
    path = str(inp.get('file_path') or inp.get('path') or '')
    if '/option-tasks/' not in path.replace('\\', '/') or not path.endswith('.json'):
        return None
    for read in (lambda: inp['content'] if str(x.get('name')).lower() == 'write' else Path(path).read_text(), lambda: Path(path).read_text()):
        try:
            data = json.loads(read())
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if isinstance(data, dict) and str(data.get('question') or '').strip() and isinstance(data.get('options'), (dict, list)):
            return {**data, 'path': path}
    return None


def _file_question(data: dict, uuid: str, bare: bool) -> dict | None:
    """B1076: `ask_of` of the question option-tasks file `data` holds, worded as its DECIDE item is (the options in
    a bracket, the recommended one marked; its 'page' or 'link' after), so the card frames its page as Needs you does."""
    whole = ' '.join(str(data['question']).split())
    m = re.search(r'\s*\[([^\]]*)\]\s*$', whole)
    # B1275: the bracket's answers first, in its order (one with no tasks is a plain reply), then stored extras
    raw = [n for n in (m.group(1).split(' / ') if m else []) if n.strip()]
    raw += [str(n.get('name', '') if isinstance(n, dict) else n).replace(' / ', ', ') for n in data['options']]
    names: list[str] = []
    key = lambda n: re.sub(r'\s*\(recommended\)', '', n, flags=re.I).strip().lower()
    for name in raw:  # options: a dict of option -> tasks, or a plain list of option names
        name = ' '.join(name.split()).replace('[', '(').replace(']', ')')
        if not name:
            continue
        same = [i for i, n in enumerate(names) if key(n) == key(name)]
        if not same:
            names.append(name)
        elif key(name) != name.lower() and key(names[same[0]]) == names[same[0]].lower():
            names[same[0]] = name  # the stored option carries the recommended mark
    q = whole[:m.start()] if m else whole
    link = str(data.get('page') or data.get('link') or '').strip()
    line = f'DECIDE: {q}' + (f' [{" / ".join(names)}]' if names else '') + (f' {link}' if link.startswith('http') else '')
    if data.get('path'):  # B1345: stored in another project (`plan ask --project`): its card looks there
        from agent_runner.control_ask import note_store
        note_store(data['path'])
    return ask_of(line, uuid, bare)


def file_asks(rows, bare: bool = False) -> list[dict]:
    """B1061/B1076: the questions a chat asks by writing option-tasks files (`option_tasks`) since the person last
    answered, in order, read from that JSON and never from a reply's words: `ask_of` entries, 'id' the writing entry's
    uuid ('<uuid>#2'… for more in one entry). A file written again asks once, as last written. F430: a message about
    a question (`is_about`) leaves them open unless its words name one of its options. [] while the turn goes on."""
    from agent_runner.control import control_state, message_text, person_turn
    from agent_runner.feed import queued_message
    found: dict[str, tuple[dict, str]] = {}
    asking = False  # the turn that wrote them is the last one
    said: tuple[str, str] = ('', '')  # B1157: the last reply's words and uuid since the person last spoke
    asks_run: dict[str, str] = {}  # B1220: the Bash calls that ran `plan ask`: tool_use id -> the entry's uuid
    for d in rows:
        if not isinstance(d, dict) or d.get('isSidechain'):
            continue
        d = queued_message(d) or d  # typed during a turn
        if d.get('type') == 'user' and person_turn(d):
            text = message_text(d)
            if not (_about(d) and not _names_option(found, text, bare) or text.startswith('[Request interrupted')):
                found = {}
            asking = False  # F430: a reply to words about it under way leaves it open
            said = ('', '')
        elif d.get('type') == 'user' and asks_run:
            for data, uuid in _plan_ask_results(d, asks_run):  # B1220: `plan ask` stored it from a Bash call
                found.pop(data['path'], None)
                found[data['path']] = (data, uuid)
                asking = True
        elif d.get('type') == 'assistant':
            if (t := message_text(d)).strip():
                said = (t, str(d.get('uuid') or ''))
            paths: list[str] = []
            for x in (d.get('message') or {}).get('content') or ():
                if isinstance(x, dict) and x.get('type') == 'tool_use' and re.search(r'\bplan ask\b', str((x.get('input') or {}).get('command') or '')):
                    asks_run[str(x.get('id') or '')] = str(d.get('uuid') or '')
                if isinstance(x, dict) and x.get('type') == 'tool_use' and str(x.get('name')).lower() in ('write', 'edit', 'multiedit'):  # the harness's own are lower case
                    if data := _option_file(x):
                        paths += [] if data['path'] in paths else [data['path']]
                        uuid = str(d.get('uuid') or '')
                        i = paths.index(data['path']) + 1  # a file written twice in one entry keeps its place
                        found.pop(data['path'], None)
                        found[data['path']] = (data, f'{uuid}#{i}' if uuid and i > 1 else uuid)
                        asking = True
    if not found and said[0] and control_state(rows)['last'] != 'tool':
        # B1157: a turn that ends on DECIDE lines but wrote no option-tasks file still asks them (with options only)
        if got := asks_of(*said, bare):  # B1157a: Needs you (bare) keeps one with no options too
            return got
        from agent_runner.control_ask import missed_ask
        return with_context(missed_ask(*said, bare) or [], said[0])  # F880: no stored question, no bracket or no DECIDE line: a card all the same
    if not found or asking and control_state(rows)['last'] == 'tool':
        return []
    return with_context([a for data, uuid in found.values() if (a := _file_question(data, uuid, bare))], said[0])


def _plan_ask_results(d: dict, runs: dict[str, str]) -> list[tuple[dict, str]]:
    """B1220: the option-tasks files a `plan ask` Bash call of `runs` {tool_use id: uuid} stored, read from the
    'stored …: <path>' line of its result in entry `d`, each with that call's uuid."""
    out = []
    c = (d.get('message') or {}).get('content')
    for x in c if isinstance(c, list) else ():
        if not isinstance(x, dict) or x.get('type') != 'tool_result' or str(x.get('tool_use_id') or '') not in runs:
            continue
        body = x.get('content')
        text = body if isinstance(body, str) else ' '.join(str(i.get('text') or '') for i in body or () if isinstance(i, dict))
        for path in re.findall(r'^(?:stored|replaced)\b.*?: (\S+\.json)\s*$', text, re.M):
            fake = {'type': 'tool_use', 'name': 'Edit', 'input': {'file_path': path}}
            if data := _option_file(fake):
                out.append((data, runs[str(x.get('tool_use_id'))]))
    return out


def _names_option(found: dict, text: str, bare: bool) -> bool:
    """B1019: do the words after 'About your question …' in `text` name an option of a question in `found`? A
    question back is no answer."""
    said = text.split(NOT, 1)[1].strip() if NOT in text else ''
    if not said or said.endswith('?'):
        return False
    low = said.lower()
    for data, uuid in found.values():
        a = _file_question(data, uuid, bare) or {}
        names = [str(o.get('name') or '').strip().lower() for o in a.get('options') or []]
        if any(n and (low.startswith(n) or len(low) >= 4 and n.startswith(low)) for n in names):
            return True
    return False


def file_ask(rows) -> dict | None:
    """B1061: the last question `file_asks` reads, or None."""
    return ask(rows)


def chat_needs(sessions: list[dict]) -> list[dict]:
    """B832: Home's Needs you rows of the live chats in session rows `sessions` (`ui_model.session_rows`) whose answer
    ends on a DECIDE line, at once, before the run files it: {'chat' (cN), 'id' (the question's), 'title' (the chat's
    name), 'question', 'options' (maybe []), 'at' (epoch s)}. Each row's 'question' is `ask(rows, bare=True)` of its
    cached transcript read (`ui_model.chat_state`); one the run filed shows only as its item, so is left out here."""
    from agent_runner import chat_settled
    out, gone = [], set(dropped_needs())
    each = [(r, q) for r in sessions for q in (r.get('questions') or [r.get('question')])]  # B1129: every one it ends on
    for r, q in each:
        sid = r.get('sid') or ''
        if not (q and str(r.get('name', '')).startswith('c')) or f"{r['name']} {q['id']}" in gone:  # FEATURE1: dropped with its ✕
            continue
        if q['id'] in needs(sid):  # filed: its item asks it (or asked it, and it was answered there)
            continue
        if about_concept(q['question'], q.get('options')):  # F613: its concept's item asks it, or the concept was answered
            continue
        if tapped(q['question']):  # B925: an option's tasks were queued with a tap: answered
            continue
        if chat_settled.settled_question(q['question'], float(r.get('at') or 0)):  # B958: its item was settled
            continue
        if chat_settled.concept_confirmed(q['question'], q.get('options'), float(r.get('at') or 0)):  # B1085
            continue
        if chat_settled.filed_concept_settled(q['question'], q.get('options'), sid, float(r.get('at') or 0)):  # F779
            continue
        if settled_elsewhere(q['question']):  # BUG9: about another project's item, settled there
            continue
        out.append({'chat': r['name'], 'id': q['id'], 'title': r.get('title') or r['name'], 'question': q['question'],
                    'options': q['options'], 'at': int(r.get('at') or 0),
                    **{k: q[k] for k in ('context', 'vague') if q.get(k)}})  # B1336
    return out


def about_concept(question: str, options=None) -> bool:
    """F613: `question` is about a filed concept (`option_tasks.concept_about`): no card of its own. B1030: only when
    its `options` restate that concept's pick (`option_tasks.concept_pick`); a question of its own keeps its card."""
    try:
        from agent_runner import option_tasks
        return option_tasks.concept_pick(options) and option_tasks.concept_about(question) is not None
    except Exception:  # noqa: BLE001 - no plan: a card as before
        return False


def tapped(question: str) -> bool:
    """B925: `question` was answered by a tap that queued an option's stored tasks (`option_tasks.queued_already`)."""
    try:
        from agent_runner import option_tasks
        from agent_runner.control_ask import store_of
        return option_tasks.queued_already(question, store_of(question))  # B1345: in the store it was asked into
    except Exception:  # noqa: BLE001 - no notes dir: not tapped
        return False


def live_needs() -> list[dict]:
    """F486: `chat_needs` of this repository's live chats, for the `needs` command and status's Needs you, which run in
    a process of their own with no cached transcript read: one read per live chat. [] when they cannot be read."""
    try:
        from agent_runner import ui_model as U
        return chat_needs(U.control_rows(U.control_titles()))
    except Exception:  # noqa: BLE001 - a nicety of Needs you: the filed items still show
        return []


def need_lines(rows: list[dict], indent: str = '') -> list[str]:
    """F486: one 'cN - question [A (recommended) / B]' line per `chat_needs` row."""
    out = []
    for r in rows:
        opts = ' / '.join(o['name'] + (' (recommended)' if o.get('rec') else '') for o in r.get('options') or [])
        out.append(f'{indent}{r["chat"]} - {r["question"]}' + (f' [{opts}]' if opts else ''))
    return out


def with_chats(lines: list[str]) -> list[str]:
    """F486: the `needs` command's lines (`plan.needs_lines`, its count last) with the live chats' DECIDE questions
    before the count, counted too."""
    if not (chats := need_lines(live_needs())):
        return lines
    n = len(lines) - 1 + len(chats)
    return lines[:-1] + chats + ['1 thing needs you' if n == 1 else f'{n} things need you']


def decide_questions(text: str) -> list[str]:
    """F192b1: the questions Claude's message `text` ends on, in order: the trailing run of `DECIDE:` lines (each as
    `plan_question.decide_question` reads one, so a wrapped one too), blank lines between allowed. A DECIDE quoted above other
    words is none."""
    from agent_runner.plan_question import DECIDE_LINE
    out, lines = [], text.strip().splitlines()
    while lines and (q := decide_question('\n'.join(lines))):
        out.append(q)
        i = max((j for j, x in enumerate(lines) if DECIDE_LINE.match(x)), default=0)
        lines = '\n'.join(lines[:i]).strip().splitlines()
    return out[::-1]


def asks_of(text: str, uuid: str = '', bare: bool = False) -> list[dict]:
    """F192b1: `ask_of` of each question `decide_questions` reads in `text`, in order. The first keeps `ask_of`'s id;
    with `uuid`, the next ones are '<uuid>#2', '<uuid>#3'…, else each is made of its own words. With no `bare`, a
    question with no options is left out."""
    out = []
    for i, q in enumerate(decide_questions(text)):
        a = ask_of(f'DECIDE: {q}', uuid if not (uuid and i) else f'{uuid}#{i + 1}', bare)
        if a:
            out.append(a)
    return with_context(out, text)


# F192b1c: how a message that answers one of several questions begins (the page words it alike)
ANSWER, ANSWER_END = 'My answer to your question “', '”: '


def answer_to(text) -> str | None:
    """F192b1c: the question a person's message `text` names as the one it answers (`ANSWER`…`ANSWER_END`), else None."""
    if not isinstance(text, str) or not (t := text.strip()).startswith(ANSWER) or ANSWER_END not in t:
        return None
    return t[len(ANSWER):].split(ANSWER_END, 1)[0].strip()


def answered_with(question: str, text: str) -> str:
    """F192b1c: the message that answers `question` alone, `text` its words."""
    return f'{ANSWER}{question}{ANSWER_END}{text}'


def open_asks(rows, bare: bool = False) -> list[dict]:
    """F192b1c: each question the open message of transcript entries `rows` ends on (`ask`), in order, less the ones a
    person's message since named as answered (`answer_to`); a named answer that names none of them closes all, as any
    other message does. [] for none."""
    from agent_runner.control import message_text, person_turn
    from agent_runner.feed import queued_message
    named: list[tuple[int, str]] = []  # (where in `kept`, the question named)
    kept: list = []
    for d in rows:
        if isinstance(d, dict) and not d.get('isSidechain'):
            q = queued_message(d) or d
            if q.get('type') == 'user' and person_turn(q) and (n := answer_to(message_text(q))) is not None:
                named.append((len(kept), n))
                d = {**q, 'message': {**(q.get('message') or {}), 'content': f'{ABOUT}{n}{NOT}'}}  # `ask` reads it as no answer
        kept.append(d)
    every = file_asks(kept, bare)  # B1076: the option-tasks files asked them
    if not every:
        return []
    ids = {a['id'].split('#')[0] for a in every}
    at = next((i for i, d in enumerate(kept) if isinstance(d, dict) and d.get('type') == 'assistant'
               and d.get('uuid') in ids), None)
    # B891: only answers named since the message that asks: one to an earlier question closes none of these
    named = [re.sub(r'\s*\[[^\]]*\]$', '', n).strip() for i, n in named if at is None or i > at]  # its options' bracket too
    if any(n not in {a['question'].strip() for a in every} for n in named):
        return []
    return [a for a in every if a['question'].strip() not in named]


DROPPED = 'chat-needs-dropped.json'  # FEATURE1: the ids of chat questions dropped from Home's Needs you
DROPPED_KEEP = 500


def dropped_needs() -> list[str]:
    """FEATURE1: the 'chat id' keys of the questions dropped with a chat question card's ✕ (latest last); [] when none or unreadable."""
    from agent_runner import state
    try:
        got = json.loads(state.C.notes(DROPPED).read_text(encoding='utf-8'))
    except (OSError, ValueError, AttributeError):
        return []
    return [str(x) for x in got] if isinstance(got, list) else []


def drop_need(chat: str = '', id: str = '') -> dict:  # noqa: A002 - the page's argument name
    """FEATURE1: drop chat `chat`'s question `id` from Home's Needs you, kept so it does not come back."""
    from agent_runner import state
    if not id:
        return {'ok': False, 'code': 2, 'out': 'chat_need_drop: no question id', 'argv': []}
    key = f'{chat} {id}'  # by chat too: two chats can ask the same words (a hashed id)
    ids = [x for x in dropped_needs() if x != key] + [key]
    state.C.notes(DROPPED).write_text(json.dumps(ids[-DROPPED_KEEP:]), encoding='utf-8')
    return {'ok': True, 'code': 0, 'out': f'dropped {chat} question', 'argv': []}




def answers(a: dict, text: str) -> bool:
    """B965: does a person's message `text` answer question `a` (`ask_of`)? It
    (F676) names the question as the one it answers (`answer_to`, the answer passed by command) or names one of its
    options; no yes/no word list and no guess from its other words: such a reply leaves the question waiting."""
    t = (text or '').strip()
    if (n := answer_to(t)) is not None:
        return re.sub(r'\s*\[[^\]]*\]$', '', n).strip() == a['question'].strip()
    low = t.lower()
    names = [str(o.get('name') or '').strip().lower() for o in a.get('options') or []]
    return any(n and re.search(r'(?<!\w)' + re.escape(n) + r'(?!\w)', low) for n in names)


def passed_by(rows, bare: bool = True) -> list[dict]:
    """B965: the questions earlier answers in transcript entries `rows` ended on that the person's next message passed
    by (a new topic: no option named, no yes or no) and no later message answered: still open, for Needs you.
    The question `ask` leaves open is not among them."""
    from agent_runner.control import message_text, person_turn
    from agent_runner.feed import queued_message
    seg: list = []
    out: list[dict] = []
    for d in rows:
        if not isinstance(d, dict) or d.get('isSidechain'):
            continue
        d = queued_message(d) or d
        if d.get('type') == 'user' and person_turn(d) and not _about(d):
            text = message_text(d)
            if text.startswith('[Request interrupted'):
                seg.append(d)
                continue
            out = [a for a in out if not answers(a, text)]
            for a in file_asks(seg, bare):  # B1076: the questions its files asked, not its reply's words
                if not answers(a, text) and all(a['id'] != x['id'] for x in out):
                    out.append(a)
            seg = []
        seg.append(d)
    now = ask(rows, bare)
    return [a for a in out if not (now and now['id'] == a['id'])]


# B1336: a chat's question that leans on the chat ('Are you happy with both?') can't be read under Needs you alone
_LEAN = re.compile(r'\b(?:it|this|that|these|those|both|them|either|one|ones)\b', re.I)
_PLAIN = set('''a an the and or of to for in on at by with as is are was be do does did should shall would will can could
may might must i you we me my your our us he she they his her their its it this that these those both them either one ones
want like happy ok okay good fine go keep make use now then so if not no yes still also just more less which what how
why when where who there here any all some'''.split())


def vague(question: str) -> str:
    """B1336: why `question` (a DECIDE's headline) can't be understood without its chat, or '' when it can: it leans
    on it/this/both/that and names no project or thing (no name, and under three words of its own)."""
    q = re.split(r'\s\[|https?://', question or '', maxsplit=1)[0].strip()
    if not _LEAN.search(q):
        return ''
    words = re.findall(r"[\w'-]+", q)
    named = [w for w in words[1:] if w[:1].isupper() and w.lower() not in _PLAIN or re.search(r'[\d-]', w)]
    own = [w for w in words if w.lower() not in _PLAIN and len(w) > 2]
    if named or len(own) >= 3:
        return ''
    return (f'the question {q!r} leans on the chat (it, this, both, that) and names no project or thing: '
            'name the project and what is decided, so it reads alone under Needs you')


def lead_paragraph(text: str, most: int = 600) -> str:
    """B1336: the paragraph of reply `text` just before its first DECIDE line (its lines joined), '' for none; cut
    to `most` characters."""
    from agent_runner.plan_question import DECIDE_LINE
    lines = (text or '').splitlines()
    i = next((j for j, x in enumerate(lines) if DECIDE_LINE.match(x)), None)
    if i is None:
        return ''
    paras = [p for p in re.split(r'\n\s*\n', '\n'.join(lines[:i])) if p.strip()]
    if not paras:
        return ''
    p = ' '.join(paras[-1].split())
    return p if len(p) <= most else p[:most - 1].rstrip() + '…'


def with_context(asks: list[dict], text: str) -> list[dict]:
    """B1336: `asks` with 'context' (`lead_paragraph` of the reply `text`) and 'vague' (`vague`'s reason) where they apply."""
    ctx = lead_paragraph(text)
    for a in asks:
        if ctx and not a.get('context'):
            a['context'] = ctx
        if why := vague(a.get('question', '')):
            a['vague'] = why
    return asks
