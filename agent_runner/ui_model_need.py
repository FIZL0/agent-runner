"""C44: Needs you and concept details: options, answers, the chat about one, why it waits.

A module of its own (C79b): it reads the other `ui_model` parts as `U.name`, and `ui_model` re-exports its names; a
test sets `ui_model.X` to reach what is read as `U.X` here (the names tests set are)."""

from __future__ import annotations

from agent_runner.ui_model_controls import ACTIONS
from agent_runner.ui_model_lazy import U

from agent_runner import plan as P
from agent_runner import state as S
import datetime as dt
import re


# --- F83: the combined run app rework: Needs you Drop and Chat, Rename, Settings, a task's whole text ----------

def pitch_no(pid: str, how: str = 'reopen', tid: str = '', confirm: bool = False, why: str = '') -> dict:
    """F98: Not this on a pitch, for all of it or the one change `tid`: the run undoes it here and reopens or drops
    its task, with the words `why`. After a confirm, as a run control's."""
    from agent_runner import pitch
    if not pitch.PITCH_ID.fullmatch(pid or '') or how not in ('reopen', 'drop') or \
            (tid and not P.TASK_ID.fullmatch(tid)):
        return {'ok': False, 'code': 2, 'out': f'pitch_no: a pitch, reopen or drop, and a task id; not {pid!r} '
                                               f'{how!r} {tid!r}', 'argv': []}
    ask = f'Undo {tid or "all of it"} here and {how} {"its task" if tid else "the tasks"}?'
    if confirm is not True:
        return {'ok': False, 'code': 3, 'out': ask, 'confirm': ask, 'argv': []}
    why = ' '.join((why or '').split())
    row = U.need_row(pid)  # F425a
    r = U.call((['pitch', 'no', pid, f'--{how}', tid] if tid else
              ['pitch', 'no', pid] + (['--drop', 'all'] if how == 'drop' else [])) + ([f'--why={why}'] if why else []))
    if r['ok']:
        r['said'] = f'{tid or pid}: the run undoes it'
        if not pitch.changes_of(pid, state='waiting'):  # the rest of it still waits otherwise
            r['gone'] = pid
            U.keep_response(pid, row, f'Not {tid or "this"}: {how}', why)
    return r


def need_answers(row: dict) -> list[dict]:
    """C33: the answers that fit a Needs you row, the one rule for the run page, the terminal UI and the chat
    text: [{'label', 'value'}], the first one the main button. Yes / No for a CONFIRM or a yes-or-no ask, a
    concept's options (A, B, C when its copy has none), a pitch's, a DECIDE's (F181c: {name, rec}, the value its bare
    name; F181b: its pick sheet's easy answers too), Done for a blocked item; [] when only a reply fits."""
    label, said = row.get('label', ''), f'{row.get("ask", "")} {row.get("what", "")}'
    if label in ('DECIDE', 'BLOCKED') and any(isinstance(o, dict) for o in row.get('options') or []):  # B1372: BLOCKED too
        return [{'label': o['name'], 'value': o['name'], 'rec': bool(o.get('rec')),  # F713: the highlight marks it
                 **{k: str(o[k]) for k in ('plus', 'minus') if o.get(k)}}  # F840b: its +/- line on the card
                for o in row['options']]
    if row.get('options'):
        names = [str(o) for o in row['options']]
    elif label == 'CONFIRM' or re.search(r'\byes\s*(/|or)\s*no\b', said, re.I):
        names = ['Yes', 'No']
    elif label == 'CONCEPT':
        names = [o['name'] for o in U.concept_options(row.get('copy') or U.concept_copy(row.get('concept') or ''))] \
            or ['A', 'B', 'C']
    elif label == 'BLOCKED':
        names = ['Done']
    elif label == 'READY':  # F445b
        names = ['Looks good', 'Change it']  # F840a: no padding 'Not now' button
    else:
        names = []
    return [{'label': n[:1].upper() + n[1:], 'value': n[:1].upper() + n[1:]} for n in names]


def need_options(row: dict) -> list[str]:
    """F143: the possible answers to a Needs you row for a chat's first message: its answers, else a pick sheet's
    questions with theirs; [] when only a reply fits."""
    if not row.get('picks') and (answers := row.get('answers') or need_answers(row)):  # F181b: a sheet's are its questions
        return [a['label'] + (' (recommended)' if a.get('rec') else '') for a in answers]  # F713: plain text keeps it
    label = row.get('label', '')
    if label == 'DECIDE':
        try:
            from agent_runner import sheet
            from agent_runner.brief import has_sheet
            if has_sheet(row.get('id', '')):
                spec = sheet.load(S.C.notes('sheets', f'{row["id"]}.json'))
                return [f'{q.get("q") or q.get("id", "")}: ' + ' / '.join(
                            str(o) + (' (recommended)' if j == q.get('recommended') else '')
                            for j, o in enumerate(q.get('answers') or []))
                        for q in sheet.questions(spec)]
        except Exception:  # noqa: BLE001 - a sheet that does not read: the ask says where it is
            pass
    return []


def agent_said(tid: str) -> str:
    """F162a2: the last message of the agent that worked on task `tid` (its latest session's transcript), or ''."""
    try:
        from agent_runner.slots import transcript
        from agent_runner.watch import last_session
        if (last := last_session(tid)) and (path := transcript(last[1])):
            if says := [e['text'] for e in U.feed_entries(U.tail_rows(path)) if e['kind'] == 'say']:
                return says[-1]
    except Exception:  # noqa: BLE001 - no slot logs, or a transcript that does not read
        pass
    return ''


def agent_last_words(tid: str) -> str:
    """F143: the agent's last message (`agent_said`), else the task's own lines in TODO.md, uncut (what it blocked
    with); '' for neither."""
    if said := U.agent_said(tid):
        return said
    ls = P.lines(S.C.todo)
    return next(('\n'.join(P._item_block(ls, i)).strip() for _, _, t, _, i in P.iter_tasks(ls) if t == tid), '')


def need_chat_text(row: dict) -> str:
    """F143: the first message of a new control session about one Needs you row: its id and title, the agent's full
    last message (what it put to the person) and the possible answers."""
    ask, what, opts = row.get('ask') or '', row.get('what') or '', need_options(row)
    out = [f"This chat is about {row.get('id', '')} '{row.get('title') or ''}', which needs me. What was put to me:",
           ask]
    if what and what.strip(' .') not in ask:
        out.append(what)
    if (last := U.agent_last_words(row.get('id', ''))) and last not in out:
        out.append(f"The agent's last message:\n{last}")
    if opts:
        out.append('Possible answers:\n' + '\n'.join(f'- {o}' for o in opts))
    if row.get('url'):
        out.append(f'Its page: {row["url"]}')
    tid = row.get('id', '')
    out.append('Say the question and its possible answers in a few plain words, then wait for my reply. Settle it as '
               f'guide needs says once I answer; do nothing before that. BUG5: once my reply settles it, run `plan '
               f'confirm|change|shelve {tid}` (read `guide needs` first) so {tid} leaves Needs you: a decision said in '
               'this chat alone leaves the item waiting there.')
    return '\n\n'.join(x for x in out if x)


def need_id_ok(tid: str) -> bool:
    """B989: a task id, or any Needs you label need_label knows (pitch, tool, PR, ready, outcome...)."""
    return bool(tid and (U.TASK_ID.fullmatch(tid) or U.need_label(tid)))


def need_chat(tid: str, wait: bool = True) -> dict:
    """F143: Chat on a Needs you item: a new control session (`control --new --ask`) whose first message is
    `need_chat_text` of it. An id that is none, or no longer needs the person, is refused."""
    if not need_id_ok(tid):
        return {'ok': False, 'code': 2, 'out': f'need_chat: a task id (F83), not {tid!r}', 'argv': []}
    from agent_runner.status import waiting_ok
    rows, _ = U.needs_rows(waiting_ok(), dt.datetime.now())
    row = next((r for r in rows if r['id'] == tid), None)
    if row is None:
        return {'ok': False, 'code': 1, 'out': f'{tid} no longer needs you (answered already?)', 'argv': []}
    return U.new_control(need_chat_text(row), wait)


def question_answer(chat: str, id: str, text: str) -> dict:
    """F192a3: the option `text` picked on the question card of `chat` (c6) for its question `id`, which waits under
    Needs you: settles that item as its answer button does (`answer`). The chat is told as of any item it is about
    (`control_settled`), not typed the option too: whoever takes the item carries the answer out."""
    from agent_runner import chat_question
    if not re.fullmatch(r'c\d+', chat or '') or not isinstance(text, str) or not text.strip():
        return {'ok': False, 'code': 2, 'out': f'question_answer: a chat and an option; not {chat!r} {text!r}', 'argv': []}
    if not (tid := chat_question.need_of(chat, id, U.session_sid(chat))):
        return {'ok': False, 'code': 1, 'out': 'That question no longer needs you (answered already?)', 'argv': []}
    return answer(tid, text, button=True)


ACTIONS['question_answer'] = question_answer


def concept_pick(concept: str = '', text: str = '') -> dict:
    """F582: an option tapped on a chat's question about concept `concept` (its options page): approves that option on
    the concept's Needs you item as its own button does, so the item settles and its build starts. Nothing to do
    (ok) when the concept waits under Needs you no more."""
    if not re.fullmatch(r'K\d+\w*', concept or '') or not isinstance(text, str) or not text.strip():
        return {'ok': False, 'code': 2, 'out': f'concept_pick: a concept and an option; not {concept!r} {text!r}', 'argv': []}
    if not U.need_label(concept):
        return {'ok': True, 'code': 0, 'out': f'{concept} no longer needs you', 'argv': []}
    return U.answer(concept, text.strip(), button=True)


ACTIONS['concept_pick'] = concept_pick
from agent_runner.ui_model_snapshot import until_check  # noqa: E402  F427d
ACTIONS["until_check"] = until_check


def chat_need_drop(chat: str = '', id: str = '') -> dict:  # noqa: A002 - the page's argument name
    """FEATURE1: a chat question card's ✕ on Home: `chat_question.drop_need`."""
    from agent_runner import chat_question
    return chat_question.drop_need(chat, id)


ACTIONS['chat_need_drop'] = chat_need_drop


def item_state(tid: str) -> str:
    """F425a: where item `tid` stands now, in words, for the chat about a sent response."""
    try:
        from agent_runner import control_settled, pitch
        if row := U.row_of('need', tid):
            return f'it needs me again: {row["ask"]}'
        if pitch.PITCH_ID.fullmatch(tid):
            return ', '.join(f'{x["id"]} {x["state"]}' for x in pitch.changes_of(tid)) or 'the pitch is settled'
        if q := U.queue_row(tid):
            return 'blocked in the plan' if q['blocked'] else f'open in the plan ({q["state"]})'
        return control_settled.outcome(tid)[0]
    except (Exception, SystemExit):  # noqa: BLE001 - the session can read it itself
        return 'not known'


def response_chat(rid: str, text: str = '', wait: bool = True) -> dict:
    """F425a: the person's words about the sent response `rid`: a new control session (`new_control`, `wait` as there)
    whose first message is `sent_responses.first_message`. Only with words. The response goes as its chat starts, and
    comes back if the chat does not."""
    from agent_runner import sent_responses
    if not isinstance(text, str) or not text.strip():
        return {'ok': False, 'code': 2, 'out': 'response_chat: words, please', 'argv': []}
    d = sent_responses.take(rid)
    if d is None:
        return {'ok': False, 'code': 1, 'out': 'That response is gone (a chat about it was started already?)', 'argv': []}
    started = False
    try:
        r = U.new_control(sent_responses.first_message(d, item_state(d['item']), text), wait)
        started = r['ok']
        return r
    finally:
        if not started:
            sent_responses.put_back(d)


ACTIONS['response_chat'] = response_chat


def close_session(tid: str, wait: bool = True) -> dict:
    """C35: close control session `tid` (c6): its process goes, its transcript stays (`control.close_control`)."""
    from agent_runner import control as K
    return K.close_control(int(tid[1:]))


# what a run control with an 'fn' runs, given the row's id and `wait` (C35)
ROW_FNS = {'need_chat': need_chat, 'concept_chat': lambda tid, wait: U.concept_chat(tid, wait=wait),
           'close_session': close_session,
           'need_runner': lambda tid, wait: __import__('agent_runner.runner_decides', fromlist=['x']).runner_decides(tid, wait)}


def rename_chat(chat: str, title: str) -> dict:
    """F129: the person's own name for control session `chat` (c6): `control --rename N NAME`."""
    title = ' '.join(str(title or '').split())
    if not re.fullmatch(r'c\d+', chat or ''):
        return {'ok': False, 'code': 2, 'out': f'rename_chat: not a chat: {chat!r}', 'argv': []}
    if not title:
        return {'ok': False, 'code': 2, 'out': 'rename_chat: a name, please', 'argv': []}
    return U.call(['control', '--rename', chat[1:], title])


def task_text(tid: str) -> dict:
    """F85: a task's whole text, as `plan ID` prints it: {'ok', 'id', 'text'}. B1069: an outcome item's is its task's;
    the by-hand list has none."""
    from agent_runner import outcome
    if (tid or '').startswith(outcome.PREFIX):
        own = outcome.task_of(tid)
        if not U.TASK_ID.fullmatch(own):
            return {'ok': True, 'id': tid, 'text': ''}
        r = U.call(['plan', own])
        return {'ok': r['ok'], 'id': tid, 'text': r['out'] if r['ok'] else '', 'out': '' if r['ok'] else r['out']}
    from agent_runner import ready  # B1280: a ready item's is its task's too
    own = ready.task_of(tid)
    if own and U.TASK_ID.fullmatch(own):
        r = U.call(['plan', own])
        return {'ok': r['ok'], 'id': tid, 'text': r['out'] if r['ok'] else '', 'out': '' if r['ok'] else r['out']}
    if not U.TASK_ID.fullmatch(tid or ''):
        return {'ok': False, 'id': tid, 'out': f'a task id (F83), not {tid!r}'}
    r = U.call(['plan', tid])
    return {'ok': r['ok'], 'id': tid, 'text': r['out'] if r['ok'] else '', 'out': '' if r['ok'] else r['out']}


def need_why(tid: str) -> dict:
    """F162: why a Needs you item waits, for its popup: the agent's last words (`agent_said`), '' when it left no session."""
    if not need_id_ok(tid):
        return {'ok': False, 'id': tid, 'out': f'a task id (F83), not {tid!r}'}
    return {'ok': True, 'id': tid, 'text': U.agent_said(tid)}


ITEM_KEYS = ('label', 'what', 'age', 'answers', 'acts')


def concept_item(row: dict, need: dict | None = None) -> dict:
    """F197b1: the Needs you item a Concepts row carries, the same shape whether a Needs you entry waits for it
    (`need`) or not (a past or kept page): {label, what, age, answers, acts, news, news_words}."""
    if need:
        item = {k: need.get(k, '') for k in ITEM_KEYS}
    else:
        item = {'label': 'CONCEPT', 'what': row.get('title', ''), 'age': '',
                'answers': [] if row.get('history') or row.get('page') else need_answers(
                    {'label': 'CONCEPT', 'concept': row.get('concept', ''), 'copy': row.get('copy', '')}),
                'acts': []}
    item['acts'] = U.row_acts('need', need) if need else U.row_acts('concept', row)
    item.update(news=row.get('news', ''), news_words=row.get('news_words', ''))
    return item


def open_chats(ids: set[str]) -> dict[str, tuple[float, int]]:
    """F209c: {an item of `ids`: the number of the open chat about it} (`control_settled.live`: its title, what it
    was opened from, what it filed), as (begun, number); the latest begun when several. Nothing is started."""
    if not ids:
        return {}
    from agent_runner import control_settled
    try:
        live = control_settled.live()
    except Exception:  # noqa: BLE001 - no sessions readable: no chat named
        return {}
    out: dict[str, tuple[float, int]] = {}
    for n, _sid, f, about in live:
        for x in about & ids:
            if x not in out or (f.get('begun') or 0.0, n) > out[x]:
                out[x] = (f.get('begun') or 0.0, n)
    return {x: b_n for x, b_n in out.items()}


def name_chats(needs: list[dict], concepts: list[dict]) -> None:
    """F209c: each Needs you and Concepts row (and a row's item) gets 'chat', the open chat about it (`open_chats`).
    F708: a Needs you row with none gets 'chat_off', its suspended chat (`suspended_chats`), which opening it resumes."""
    got = open_chats({r['id'] for r in needs + concepts if r.get('id')} | {r['concept'] for r in needs + concepts
                                                                          if r.get('concept')})
    for r in needs + concepts:
        if hits := [got[x] for x in (r.get('id', ''), r.get('concept') or '') if x in got]:
            r['chat'] = n = max(hits)[1]
            if isinstance(r.get('item'), dict):
                r['item']['chat'] = n
    off = suspended_chats({r['id'] for r in needs if r.get('id') and 'chat' not in r})
    for r in needs:
        if 'chat' not in r and r.get('id') in off:
            r['chat_off'] = off[r['id']]


def suspended_chats(ids: set[str], numbers=None, live=None, sid_of=None, facts=None, about=None,
                    resumable=None) -> dict[str, int]:
    """F708: {an item of `ids`: the number of its latest suspended chat}: a chat about it whose process ended, not
    closed by the person, with a conversation left to resume. Nothing is started."""
    if not ids:
        return {}
    try:
        from agent_runner import control as K, control_held as H, control_settled as CS
        from agent_runner.slots import transcript
        numbers, live, sid_of = numbers or H.numbers, live or K.control_live, sid_of or K.control_kept_sid
        facts, about, resumable = facts or CS.facts, about or CS.about, resumable or (lambda sid: bool(transcript(sid)))
        out: dict[str, int] = {}
        for n in numbers():
            if live(n) or not (sid := sid_of(n)) or (f := facts(sid)).get('closed'):
                continue
            hit = about(n, sid, f) & ids
            if hit and resumable(sid):
                out.update({x: n for x in hit})  # numbers() is in order: the latest wins
        return out
    except Exception:  # noqa: BLE001 - no sessions readable: none named
        return {}


# --- F192d3: one tap queues the tasks stored for a DECIDE's option (option_tasks) -------------------------------

def option_counts(row: dict) -> dict[str, int]:
    """F192d3: {option: how many tasks it queues} stored for a DECIDE row's question (`option_tasks.counts`)."""
    if row.get('label') != 'DECIDE' or not row.get('what'):
        return {}
    try:
        from agent_runner import option_tasks
        return option_tasks.counts(row.get('what_filed') or row['what'], item=str(row.get('id') or ''))  # B1022: by item id first
    except Exception:  # noqa: BLE001 - no notes readable: plain answers
        return {}


def _tasks_words(n: int) -> str:
    return f'{n} task{"" if n == 1 else "s"}'


_need_answers_plain = need_answers


def need_answers(row: dict) -> list[dict]:  # noqa: F811 - F192d3: the plain answers, each with its stored task count
    out = _need_answers_plain(row)
    if out and (got := option_counts(row)):
        for a in out:
            if n := got.get(a['value']):
                a.update(tasks=n, label=f'{a["label"]} · queues {_tasks_words(n)}')
    return out


from agent_runner.ui_model_actions import answer as _answer_sends  # noqa: E402


def answer(tid: str, text: str, button: bool = False, note: str = '', keys=None) -> dict:  # noqa: F811
    """F192d3: a button's answer to a DECIDE whose option has stored tasks queues them (`option_tasks.queue`, once
    however often it is pressed) and settles the item with that said, instead of leaving the work to a session; every
    other answer as `_answer_sends`."""
    row = U.need_row(tid) if button and U.TASK_ID.fullmatch(tid or '') and U.need_label(tid) == 'DECIDE' else None
    q = (row or {}).get('what_filed') or (row or {}).get('what') or ''
    if not q or not option_counts(row).get(text):
        return _answer_sends(tid, text, button, note, keys)  # B1107: a pitch's shown change keys
    from agent_runner import option_tasks
    queued = option_tasks.queue(q, text, item=tid)  # B1022
    if not queued:  # queued already by another press: the item settles as it would anyway
        return _answer_sends(tid, text, button, note)
    words = f'its {_tasks_words(len(queued))} are queued already; do not file them again'
    r = _answer_sends(tid, text, button, f'{note.strip()} ({words})' if note.strip() else words)
    option_tasks.drop(q, item=tid)
    r['queued'] = len(queued)
    if r.get('ok'):
        r['said'] = f'{text}: {_tasks_words(len(queued))} queued'
    return r


ACTIONS['answer'] = answer


# --- F611: goal tasks held for a person's OK (goal_loop.held_cards / held_rows) -------------------------------

from agent_runner.ui_model_queue import needs_rows as _needs_rows_plain  # noqa: E402


def goal_held_needs() -> list[dict]:
    """F611: a Needs you item per goal task held for a person's OK, with its Merge and Not yet buttons."""
    from agent_runner import asks
    out = []
    for c in asks.goal_held_cards():
        row = {'label': 'DECIDE', 'id': c['id'], 'concept': '', 'title': f'goal {c["goal"]}', 'what': c['what'],
               'url': '', 'ask': c['what'], 'ask_short': c['what'], 'age': '', 'detail': '', 'goal_held': c['goal'],
               'options': list(c['answers'])}
        row['answers'] = [{'label': a, 'value': a} for a in c['answers']]
        out.append(row)
    return out


def needs_rows(waiting, now: dt.datetime) -> tuple[list[dict], list[dict]]:  # noqa: F811 - F611: held goal tasks too
    needs, concepts = U._needs_rows_plain(waiting, now)
    have = {n['id'] for n in needs}
    return needs + [r for r in goal_held_needs() if r['id'] not in have], concepts


def goal_held_rows() -> list[dict]:
    """F611: the goal tasks held for a person's OK, for the run page (`goal_loop.held_rows`); [] when unreadable."""
    try:
        from agent_runner import asks, goal_loop
        return goal_loop.held_rows(asks.C.notes())
    except Exception:  # noqa: BLE001 - no notes or goals: none held
        return []


from agent_runner.ui_model_snapshot import snapshot as _snapshot_plain  # noqa: E402


def snapshot(*a, **kw) -> dict:  # noqa: F811 - F611: the held goal tasks on the run page
    out = _snapshot_plain(*a, **kw)
    out['goal_held'] = goal_held_rows()
    return out


_answer_goal_plain = answer


def answer(tid: str, text: str, button: bool = False, note: str = '', keys=None) -> dict:  # noqa: F811
    """F611: Merge or Not yet on a held goal task's card goes to `asks.answer_goal_held`; every other answer as
    before."""
    if button and tid in {r['task'] for r in goal_held_rows()}:
        from agent_runner import asks
        said = asks.answer_goal_held(tid, text)
        merged = text.strip().casefold() == 'merge'
        return {'ok': True, 'code': 0, 'out': said, 'said': said, 'argv': [], **({'gone': tid} if merged else {})}
    return _answer_goal_plain(tid, text, button, note, keys)


ACTIONS['answer'] = answer


# --- F655: the Needs you digest (digest.py): its card in the snapshot, Take all recommended, Close ---------------

_snapshot_digestless = snapshot


def snapshot(*a, **kw) -> dict:  # noqa: F811
    out = _snapshot_digestless(*a, **kw)
    from agent_runner import digest
    if got := digest.snapshot_card(out.get('needs') or []):
        out['needs_digest'] = got
    return out


def digest_take() -> dict:
    """F655: the digest card's Take all recommended."""
    from agent_runner import digest
    return digest.take_all(snapshot().get('needs') or [], ACTIONS['answer'])


def digest_close() -> dict:
    """F655: the digest card's Close, until tomorrow's."""
    from agent_runner import digest
    return digest.close()


ACTIONS.update({'digest_take': digest_take, 'digest_close': digest_close})


# --- F697: a merge held by the main checkout's edits (edits_held ask file) as a Needs you row ----------------------

_needs_rows_editless = needs_rows


def needs_rows(waiting, now: dt.datetime) -> tuple[list[dict], list[dict]]:  # noqa: F811
    needs, concepts = _needs_rows_editless(waiting, now)
    from agent_runner import edits_held
    try:
        extra = edits_held.cards()
    except Exception:  # noqa: BLE001 - no notes: nothing held
        extra = []
    have = {n['id'] for n in needs}
    needs = needs + [r for r in extra if r['id'] not in have]
    return needs_in_order(needs, {w[1]: w[7] for w in waiting if len(w) > 7 and w[7]}), concepts


def needs_in_order(needs: list[dict], stamps: dict[str, str]) -> list[dict]:
    """B1068: the page's Needs you rows (plan, goal-held and edits-held ones together) in `[run] needs_order`, as
    `needs` and status list them. An item with no `(asked …)` stamp takes its ask file's time, so an old plan ask
    with an ask file does not sit below every stamped one."""
    import datetime as dt
    from agent_runner import asks
    stamps = dict(stamps)
    for n in needs:
        if not stamps.get(n['id']):
            try:
                t = (asks.C.notes('asks') / f"{n['id']}.json").stat().st_mtime
                stamps[n['id']] = dt.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M')
            except Exception:  # noqa: BLE001 - no ask file: unstamped
                pass
    rows = [(n.get('label'), n['id'], n) for n in needs]
    return [r[2] for r in P.in_order(rows, stamps, P.needs_cfg()['order'])]


# --- B1041: only a published options page gets the options-page button; a plain web link stays a plain link ----------

OPTIONS_PAGE = re.compile(r'^https://claude\.ai/\S+|/concept/[A-Za-z]+\d+\w*/?(?:[?#].*)?$')


def options_page(url: str, frame: str = '') -> bool:
    """B1041: whether link `url` is a published options page (a claude.ai artifact, the run page's /concept/<ID>,
    or one with a local copy: `frame`); a GitHub or any other plain web link is not."""
    return bool(frame) or bool(url and OPTIONS_PAGE.search(url.strip()))


# --- F793: Needs you items with the same cause are one card; its answer reopens the folded ones too ----------------

_needs_rows_unfolded = needs_rows


def needs_rows(waiting, now: dt.datetime) -> tuple[list[dict], list[dict]]:  # noqa: F811
    from agent_runner import outcome_triage
    needs, concepts = _needs_rows_unfolded(waiting, now)
    try:  # B1191: one card per device
        from agent_runner import shared_tools
        devs = {k: v.get('label') or k for k, v in shared_tools.specs().items()}
    except Exception:  # noqa: BLE001 - no project config: fold by cause only
        devs = {}
    return outcome_triage.fold_same_cause(needs, devs), concepts


_answer_unfolded = answer


def answer(tid: str, text: str, button: bool = False, note: str = '', keys=None) -> dict:  # noqa: F811
    from agent_runner import outcome_triage
    out = _answer_unfolded(tid, text, button, note, keys)
    if out.get('ok'):
        for other in outcome_triage.folded.pop(tid, []):
            try:
                _answer_unfolded(other, text, button, note, keys)
            except Exception:  # noqa: BLE001 - the folded one shows again as its own card
                pass
    return out


ACTIONS['answer'] = answer


# --- F733d: the Review tab: changes waiting for approval, off Needs you but for one count line -------------------

REVIEW_KEY = re.compile(r'[A-Za-z]+\d+\w*@[0-9a-f]{4,40}')


def review_split(needs: list[dict]) -> tuple[list[dict], list[dict], int]:
    """F733d: (the Needs you rows but the pitches, the pitches' rows for the Review tab, how many changes wait). Each
    review row gets `keys`, the keys of the changes it shows, which its Approve sends (F733e)."""
    rest, review = [], []
    for n in needs:
        (review if n.get('label') == 'PITCH' else rest).append(n)
    count = 0
    if review:
        from agent_runner import pitch
        try:
            d = pitch.read()
        except (OSError, ValueError, KeyError):
            d = {'changes': [], 'pitches': []}
        for r in review:
            xs = pitch.changes_of(r['id'], d, 'waiting')
            r['keys'] = [x['key'] for x in xs]
            r['changes'] = [{'id': x['id'], 'key': x['key'], 'title': pitch.short_title(x),
                             'held': pitch.held_after(d, x) or ''} for x in xs]
            count += len(xs)
        rest += [r for r in review if not r['keys']]  # no change waits: it stays a Needs you card, never lost
        review = [r for r in review if r['keys']]
    return rest, review, count


def review_line(count: int) -> str:
    return f'{count} change{"s" * (count != 1)} to review' if count else ''


_snapshot_reviewless = snapshot


def snapshot(*a, **kw) -> dict:  # noqa: F811
    out = _snapshot_reviewless(*a, **kw)
    needs, review, count = review_split(out.get('needs') or [])
    out['needs'], out['review'] = needs, review
    if count:
        out['needs_review'] = {'count': count, 'line': review_line(count)}
        from agent_runner import digest
        got = digest.snapshot_card(needs, review=count)
        if got:
            out['needs_digest'] = got
        else:
            out.pop('needs_digest', None)
    return out


def review_approve(pid: str = '', keys=None) -> dict:
    """F733d: a Review entry's Approve (one change) or Approve all: `pitch approve PITCH KEY...` with the keys the
    tab showed, so a change that joined the pitch since stays waiting (F733e)."""
    from agent_runner import pitch
    keys = [str(k) for k in (keys or [])]
    if not pitch.PITCH_ID.fullmatch(str(pid or '')) or not keys or not all(REVIEW_KEY.fullmatch(k) for k in keys):
        return {'ok': False, 'code': 2, 'out': f'review_approve: a pitch and the keys of its changes; not {pid!r} {keys!r}',
                'argv': []}
    return U.call(['pitch', 'approve', pid, *keys])


ACTIONS['review_approve'] = review_approve


# --- F832: asks waiting on the same device or host (their --recheck host:/tool:) are one card -----------------------

_needs_rows_devicewise = needs_rows


def needs_rows(waiting, now: dt.datetime) -> tuple[list[dict], list[dict]]:  # noqa: F811
    from agent_runner import need_device_fold, outcome_fold, until
    needs, concepts = _needs_rows_devicewise(waiting, now)
    try:
        needs = need_device_fold.fold_by_device(needs, label=until.label, folded=outcome_fold.folded)
    except Exception:  # noqa: BLE001 - no project notes: unfolded
        pass
    try:  # F836: one 'Connect <device>: N tasks wait' card per device
        from agent_runner import need_device_card, shared_tools
        devs = {k: v.get('label') or k for k, v in shared_tools.specs().items()}
        needs = need_device_card.device_cards(needs, devs, outcome_fold.folded)
    except Exception:  # noqa: BLE001 - no project config: as folded so far
        pass
    return needs, concepts


# --- F831: what the Needs-you review closed or reworded (need_review_sweep.filtered), a fold on the run page ---------

_snapshot_unfiltered = snapshot


def review_filtered_rows(root=None) -> list[dict]:
    """The review's closes and rewordings, newest first: id, what ('Closed'/'Reworded'), reason, before, after."""
    try:
        from agent_runner import asks, need_review_sweep
        got = need_review_sweep.filtered(root if root is not None else asks.C.root)
    except Exception:  # noqa: BLE001 - no notes or log: nothing filtered
        return []
    return [{'id': str(v.get('id', '')), 'what': 'Closed' if v.get('action') == 'close' else 'Reworded',
             'reason': str(v.get('reason') or ''), 'before': str(v.get('before') or ''),
             'after': str(v.get('after') or '') if v.get('action') == 'rewrite' else ''} for v in got]


def snapshot(*a, **kw) -> dict:  # noqa: F811
    out = _snapshot_unfiltered(*a, **kw)
    out['need_filtered'] = review_filtered_rows()
    return out


# --- B1297b: items filed without options get Yes / No, repeated options fold, the shown question loses run's notes --

_YESNO_HEAD = re.compile(r'^\s*(?:DECIDE:\s*)?(should|may|can|could|do|does|did|is|are|will|would|shall|'
                         r'publish|merge|keep|delete|drop|ship|release|land|allow|use|add|remove)\b', re.I)
_OPEN_HEAD = re.compile(r'^\s*(?:DECIDE:\s*)?(which|what|how|when|where|who|why)\b', re.I)
_RUN_NOTES = re.compile(r'\s*(?:\(asked with run ask:[^)]*\)|I recommend (?:yes|no)\.?)', re.I)
_DROP_WORDS = {'drop', 'drop it', 'drop the task', 'drop this', 'drop this task'}
_REC = re.compile(r'\s*\(recommended\)\s*$', re.I)


def shown_question(text: str) -> str:
    """B1297b: the question as a card shows it, without 'I recommend yes.' and '(asked with run ask: ...)'."""
    return ' '.join(_RUN_NOTES.sub('', text or '').split())


def yes_no_question(text: str) -> bool:
    """B1297b: a plain yes-or-no question (Should, May, Can, 'Publish X?'); never Which, What, How."""
    q = shown_question(text)
    return q.endswith('?') and bool(_YESNO_HEAD.match(q)) and not _OPEN_HEAD.match(q)


def fold_answers(answers: list[dict]) -> list[dict]:
    """B1297b: options that repeat one another or the card's own Drop become one; 4 at most, the recommended kept."""
    seen, out = set(), []
    for a in answers:
        key = ' '.join(_REC.sub('', a['value']).lower().strip(' .!').split())
        if key in _DROP_WORDS or key in seen:
            continue
        seen.add(key)
        out.append(a)
    if len(out) > 4:
        rec = [a for a in out if a.get('rec')]
        out = (rec + [a for a in out if not a.get('rec')])[:4]
        out.sort(key=answers.index)
    return out


_need_answers_unfolded = need_answers


def need_answers(row: dict) -> list[dict]:  # noqa: F811
    out = _need_answers_unfolded(row)
    if out:
        for a in out:  # a plain-string '(recommended)' option: the highlight, the value as filed
            if _REC.search(a['label']):
                a['label'], a['rec'] = _REC.sub('', a['label']), True
        return fold_answers(out)
    if row.get('label') == 'DECIDE' and yes_no_question(row.get('what') or ''):
        rec = re.search(r'\bI recommend yes\b', row.get('what') or '', re.I) is not None
        return [{'label': 'Yes', 'value': 'Yes', 'rec': rec}, {'label': 'No', 'value': 'No', 'rec': False}]
    return []


_needs_rows_noisy = needs_rows


def needs_rows(waiting, now: dt.datetime) -> tuple[list[dict], list[dict]]:  # noqa: F811
    needs, concepts = _needs_rows_noisy(waiting, now)
    for r in needs:
        if r.get('label') == 'DECIDE' and r.get('what'):
            r['answers'] = need_answers(r)  # read from the words as filed, then the shown question
            if (shown := shown_question(r['what'])) != r['what']:
                r['what_filed'], r['what'] = r['what'], shown
    return needs, concepts
