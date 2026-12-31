"""F192a2: Chat about this on the question card: the mark above the box, the send, the card's return.

    python3 tests/test_web_question_chat.py
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from _check import check, eq, report
from _web import in_tmp

import test_web_question as Q
from agent_runner import web as W  # noqa: E402

ABOUT = 'About your question “Which <look>?” (not my answer): '

# on top of the question card's own driver: the box, what is kept of the tab, and a send as send() makes it
MORE = r"""
let focused = 0, tab = TAB, box = {};
document.querySelector = s => s === '[data-in]' ? box : null;
const kbFocus = t => { if (t === box) focused++ };
tabStore.get = () => tab; tabStore.set = (k, v) => { tab = v };
for (const x of questionMarks(tab)) QN.mark.set(...x);
const chat = (id = 'u1') => tap({qchat: id}), unchat = () => tap({qunchat: 'c1'});
const what = () => dock.includes('data-qunchat') ? 'mark' : kind();
const type = (text, to = 'c1') => questionOn.send(to, text, (words, more) => outbox('chat_to', {text: words, to}, more));
const gone = () => { const x = S.ob.at(-1); S.ob = []; S.sent.c1 = {at: now, pending: [{text: x.args.text, state: 'sent'}]}; render() };
const clear = async () => { await pass(20000); if (S.sent.c1) S.sent.c1.pending = []; render() };
"""


def run(tmp: Path, steps: str, tab: str = '') -> list | None:
    with mock.patch.object(Q, 'DRIVER', Q.DRIVER.replace('(async', MORE.replace('TAB', json.dumps(tab)) + '(async', 1)):
        return Q.run(tmp, steps)


def test_mark(tmp: Path) -> None:
    out = run(tmp, """
      live(ASK); say(dock); chat('other'); say(what()); chat(); say(what(), focused, sent.length, dock);
      unchat(); say(what()); await pass(600); unchat(); say(what(), tab); chat(); say(what());
      await pass(600); chat(); say(what()); await pass(600); S.thread = FD.n = 'c2'; FD.live = null; render(); say(what()); S.thread = FD.n = 'c1'; render(); say(what());""")
    if out is None:
        return
    check('data-qchat="u1">Chat about this<' in out[0][0], 'the card has Chat about this', out[0][0])
    eq(out[1], ['card'], 'a tap meant for another question does nothing')
    eq(out[2][:3], ['mark', 1, 0], 'a tap marks the question and focuses the box; nothing is sent')
    check('Which &lt;look>?' in out[2][3] and 'data-qpick' not in out[2][3], 'the mark says the question, and has no options', out[2][3])
    check('qmin' in out[2][3] and 'grow ell' in out[2][3] and 'class="q"' not in out[2][3], 'B854a: the card minimizes to its one line, so the chat shows', out[2][3])
    eq(out[3], ['mark'], 'a double tap does not take the mark away')
    eq(out[4], ['card', ''], 'its ✕ brings the card back')
    eq(out[5], ['card'], 'nor does a double tap on it mark again')
    eq([x[0] for x in out[6:]], ['mark', '', 'mark'], 'the mark is its own chat\'s')


def test_send(tmp: Path) -> None:
    out = run(tmp, """
      live(ASK); chat(); type('why?'); say(sent[0].args, sent[0].about.id, what(), tab);
      gone(); say(what()); live(ASK); say(what()); await clear(); say(what());
      pick(1); say(what()); await pass(6000); say(sent.map(x => x.args.text), toasts.length, what());
      gone(); await clear(); live(null); say(what()); live({...ASK, id: 'u2'}); say(what());""")
    if out is None:
        return
    eq(out[0], [{'text': ABOUT + 'why?', 'to': 'c1'}, 'u1', '', ''], 'the words go as a message about the question, and the card leaves for good (F601)')
    eq([x[0] for x in out[1:4]], [''] * 3, 'it stays gone: sent, in the chat, and while /live says it (F601)')
    eq(out[4], ['held'], 'an option of it can be picked then')
    eq(out[5], [[ABOUT + 'why?', 'Small & flat'], 0, ''], 'and goes as the answer')
    eq([x[0] for x in out[6:]], ['', 'card'], 'then the card is gone, until another question')


def test_other_question(tmp: Path) -> None:
    out = run(tmp, """
      live(ASK); chat(); type('why?'); gone(); live({...ASK, id: 'u2', question: 'Second?'}); say(dock);
      live(null); say(what());
      live(ASK); await pass(600); chat(); live(null); type('and?'); gone(); await clear(); say(what(), sent.at(-1).args.text);""")
    if out is None:
        return
    check('Second?' in out[0][0], 'a new question takes the place of the one talked about', out[0][0])
    eq(out[1], [''], 'which does not come back after it')
    eq(out[2], ['', ABOUT + 'and?'], 'a question answered elsewhere while marked: its card does not come back')


def test_typed(tmp: Path) -> None:
    out = run(tmp, """
      live(ASK); chat(); type('why?'); gone(); live(ASK); await clear();
      type('blue'); say(what(), sent.at(-1).args.text); gone(); live(null); await clear(); say(what());""")
    if out is None:
        return
    eq(out, [['', 'blue'], ['']], 'a message typed with no mark is the answer, as before, and the card stays gone')


def test_command(tmp: Path) -> None:
    out = run(tmp, """
      live(ASK); chat(); type('/compact'); say(sent[0].args.text, what());
      gone(); await clear(); say(what()); type('why?'); gone(); await clear(); say(what());
      await pass(600); chat(); type('/etc/hosts is it?'); say(sent.at(-1).args.text); await pass(600); chat(); type('!important'); say(sent.at(-1).args.text);""")
    if out is None:
        return
    eq(out[:3], [['/compact', 'mark'], ['mark'], ['']], 'a command goes as it is, the mark stays, and the card leaves after the send (F601)')
    eq(out[3:], [[ABOUT + '/etc/hosts is it?'], [ABOUT + '!important']], 'words that only look like one are about the question')


def test_reload(tmp: Path) -> None:
    tab = json.dumps([['c1', Q.ASK], ['s1', Q.ASK], ['c2', {'id': 1}]])
    out = run(tmp, "live(null); say(what()); type('why?'); say(sent[0].args.text); say([...QN.mark.keys()]);", tab)
    if out is None:
        return
    eq(out, [['mark'], [ABOUT + 'why?'], [[]]], 'a reload keeps the mark, as it keeps the draft; a broken one is left out')


def test_talked_about(tmp: Path) -> None:
    """F430: /live is the one word on it."""
    out = run(tmp, """
      say(what()); live(ASK); say(what()); pick(0); await pass(6000); say(sent.map(x => x.args.text));
      S.ob = []; S.sent = {}; QN.sent.clear(); live(ASK); chat(); type('why?'); gone(); live(ASK); await clear(); say(what());
      live(null); say(what()); await pass(20000); say(what());""")
    if out is None:
        return
    eq(out[:3], [[''], ['card'], [['Full']]], 'a page just loaded has the card from /live, and its option is sent')
    eq(out[3:], [[''], [''], ['']], 'talked about here and answered elsewhere: the card goes')


def test_called(tmp: Path) -> None:
    page = W.PAGE.read_text(encoding='utf-8')
    send = page[page.index('async function send(by)'):]
    check('questionOn.send(to,msg,' in send[:send.index('\n}\n')], 'the box sends through the mark')
    back = page[page.index('function obEditBack('):]
    check('questionMark(t,x.about)' in back[:back.index('\n}\n')], 'a message taken back into the box is still about its question')


def test_options_page(tmp: Path) -> None:
    """F582: a DECIDE with a concept's page link after its bracket shows 'Open the options page' on its card."""
    from agent_runner.chat_question import ask_of
    a = ask_of('DECIDE: Which README layout? [A (recommended) / B / C] https://claude.ai/public/artifacts/k1')
    eq(a and a.get('page'), 'https://claude.ai/public/artifacts/k1', 'the link is the ask\'s page')
    check('page' not in (ask_of('DECIDE: Which? [A / B]') or {}), 'no link, no page')
    plan = (W.PAGE_DIR / '140-plan.js').read_text(encoding='utf-8')
    shared = plan[plan.index('function conceptQuestionHTML('):]
    shared = shared[:shared.index('\n}\n') + 3]
    stub = 'globalThis.conceptFrame = n => n.frame ? `<div class="cframe">${n.frame}|${n.url}|Full page</div>` : "";\n' + \
        shared.replace('function conceptQuestionHTML(', 'globalThis.conceptQuestionHTML = function(', 1)
    out = run(tmp, stub + """live({...ASK, page: 'https://claude.ai/public/artifacts/k1'}); say(dock); live(ASK); say(dock);
      live({...ASK, page: 'https://claude.ai/public/artifacts/k1', frame: 'concept/K9'}); say(dock);
      say(conceptQuestionHTML({id: 'K9', frame: 'concept/K9', url: 'https://claude.ai/public/artifacts/k1'}, 'BTNS'));""")
    if out is None:
        return
    check('href="https://claude.ai/public/artifacts/k1"' in out[0][0] and 'Open the options page' in out[0][0] and 'target=' not in out[0][0],
          'with no local copy the card links the options page, in the same window', out[0][0])
    check('Open the options page' not in out[1][0], 'a question with no page has no link', out[1][0])
    frame = 'class="cframe">concept/K9|https://claude.ai/public/artifacts/k1|Full page'
    check(frame in out[2][0] and 'Open the options page' not in out[2][0], 'a page with a local copy is framed on the card', out[2][0])
    check(out[2][0].index(frame) < out[2][0].index('data-qpick'), 'the frame stands above the options, as in Needs you', out[2][0])
    eq(out[3][0], f'<div {frame}</div>BTNS', 'Needs you and the Concepts view draw the same frame and buttons through the one builder')


def test_one_builder(tmp: Path) -> None:
    """F582: Needs you, the Concepts view and a chat's question card all draw a concept question with conceptQuestionHTML."""
    src = {f: (W.PAGE_DIR / f).read_text(encoding='utf-8') for f in ('070-plan.js', '070-plan_need.js', '070-plan_task.js', '023-question.logic.js', '024-questionchat.logic.js')}
    plan = ''.join(src[f] for f in ('070-plan.js', '070-plan_need.js', '070-plan_task.js'))
    need = plan[plan.index('const needCard='):]
    check('conceptQuestionHTML(n,needBtns(n,i))' in need[:need.index('\n')], 'Needs you uses the builder')
    con = plan[plan.index('function conceptNeedCard('):]
    check('conceptQuestionHTML(ns[j],needBtns(ns[j],j))' in con[:con.index('\n}\n')], 'the Concepts view uses the builder')
    check('conceptFrame(' not in plan, 'no view frames the page on its own')
    check(src['023-question.logic.js'].count('questionCardBody(') == 2 and 'conceptQuestionHTML(' in src['024-questionchat.logic.js'],
          'both chat question cards go through the builder')
def test_need_card(tmp: Path) -> None:
    """F633: a chat question that is a concept's item under Needs you shows that item's own card: page strip, A-D, Go with."""
    stub = ('globalThis.isAnswer = k => k.startsWith("need_ans"); globalThis.conceptQuestionHTML = (n, b) => `<div class="cframe">${n.frame}</div>` + b;'
            'globalThis.conceptPickHTML = (n, i) => `PICK:${n.id}:${i}:` + ["A","B","C","D"].join("");')
    out = run(tmp, stub + """S.snap = {needs: [{id: 'x'}, {id: 'K9', label: 'CONCEPT', frame: 'concept/K9', acts: ['need_answer1', 'need_answer2', 'need_later']}]};
      live({...ASK, concept: 'K9'}); say(dock); live({...ASK, need: 'c3'}); say(dock);""")
    if out is None:
        return
    check('<div class="cframe">concept/K9</div>PICK:K9:1:ABCD' in out[0][0] and 'data-qchat' in out[0][0], 'the item\'s card, with Chat about this', out[0][0])
    check('PICK' not in out[1][0] and 'Go with A' in out[1][0], 'with no such item, the lettered rows of its own', out[1][0])


def test_concept_pick(tmp: Path) -> None:
    """F582: an option tapped on a chat question about a concept approves that option on the concept's item too."""
    out = run(tmp, """live({...ASK, frame: 'concept/K31', concept: 'K31'}); pick(1); await pass(6000);
      say(sent.map(x => [x.name, x.args])); sent.length = 0; S.ob = []; live({...ASK, id: 'u2'}); pick(0, 'u2'); await pass(6000); say(sent.map(x => x.name));""")
    if out is None:
        return
    eq(out[0][0], [['chat_to', {'text': 'Small & flat', 'to': 'c1'}], ['concept_pick', {'concept': 'K31', 'text': 'Small & flat'}]],
       'the chat gets the answer, and the concept item is approved with it')
    eq(out[1][0], ['chat_to'], 'a question about no concept approves nothing')
    from agent_runner import ui_model as U
    got = []
    with mock.patch.dict(U.__dict__, {'need_label': lambda t: 'CONCEPT' if t == 'K31' else '',
                                      'answer': lambda t, x, button=False: got.append((t, x, button)) or {'ok': True}}):
        U.concept_pick('K31', 'Small')
        r = U.concept_pick('K32', 'Small')
    eq(got, [('K31', 'Small', True)], 'concept_pick answers the item as its own button does (plan confirm on it)')
    check(r['ok'] and not got[1:], 'a concept no longer waiting is left alone')


def bar(html: str) -> str:
    """the popup bar of a card, its words and ids taken out: what every popup's bar shares"""
    import re
    b = html[html.index('<div class="row pbar'):]
    b = b[:b.index('</button></div>') + len('</button></div>')]
    b = re.sub(r'<span class="grow (q|ell)">.*?</span>(<span class="(qcount )?small">[^<]*</span>)?', '<T>', b)
    b = re.sub(r'="[^"]*"', '=""', b)
    return re.sub(r' data-(qrowmin|qrowshow|qmin|qshow|qgone|tmin|tshow|tgone)', ' data-x', b)


def test_popup_bar(tmp: Path) -> None:
    """F585: one popup bar on every popup card; minimise folds it, ✕ hides it until something new comes"""
    import test_web_question_dismiss as D
    out = D.run(tmp, """
      live(ASK); say(dock); tap({qmin: 'u1'}); say(dock); await pass(600); tap({qshow: 'u1'}); await pass(600);
      tap({qgone: 'u1'}); say(dock); live(ASK); say(dock); live({...ASK, id: 'u2'}); say(dock);
      FD.live = {ok: true, asks: [ASK, {...ASK, id: 'u3', question: 'And?'}]}; QN.gone.clear(); render(); say(dock);""")
    if out is None:
        return
    from _web import logic_js
    rows = [{'id': 'F1', 'title': 'a', 'state': 'after'}]
    whole, line = logic_js([['chatTaskHTML', 'c3', rows, False, [], []], ['chatTaskHTML', 'c3', rows, True, [], []]])
    card, mini, closed, still, new, many = (x[0] for x in out)
    eq(bar(card), bar(whole), 'the question card and the task card have the same bar')
    check('class="chip tchip"' in line, 'F685: the minimised task card is a chip on the session row, not a bar', line)
    eq(bar(many), bar(card), 'a card of several questions has it too')
    check('qmin' in mini and 'data-qpick' not in mini and 'data-qshow="u1"' in mini, 'minimise folds the card to its bar', mini)
    check('data-taskgo' not in line, 'minimise folds the task card to its bar', line)
    check('class="icon pclose" data-qgone="u1"' in card and 'data-tgone="c3"' in whole, 'each bar has its ✕', card)
    eq((closed, still), ('', ''), '✕ hides the card, and the same question does not bring it back')
    check('data-qpick' in new and 'data-qgone="u2"' in new, 'a new question comes open', new)
    gone = logic_js([['chatTaskGone', 'F1', rows], ['chatTaskGone', 'F1', rows + [{'id': 'B2'}]], ['chatTaskGone', '', rows]])
    eq(gone, [True, False, False], 'a closed task card stays closed until its tasks change')


def test_own_letters(tmp: Path) -> None:
    """B1044b: a DECIDE whose options carry their own letters keeps them in letter order; the recommended one is still starred."""
    from agent_runner.chat_question import ask_of
    a = ask_of('DECIDE: Which icon? [B: blue up arrow (recommended) / A: green dot / C: red cross / D: none]') or {}
    eq([o['name'][:1] for o in a.get('options', [])], ['A', 'B', 'C', 'D'], 'the options stand at their own letters')
    eq([o['rec'] for o in a.get('options', [])], [False, True, False, False], 'B is still the recommended one')
    b = ask_of('DECIDE: Which? [B (recommended) / A / C]') or {}
    eq([o['name'] for o in b.get('options', [])], ['A', 'B', 'C'], 'bare letters too')
    c = ask_of('DECIDE: Which? [Small / Full (recommended)]') or {}
    eq([o['name'] for o in c.get('options', [])], ['Full', 'Small'], 'options with no letters: the recommended first, as before')


def test_concept_frame_b1044a(tmp: Path) -> None:
    """B1044a: a concept question's link frames that concept's copy, whatever form of the artifact link it carries."""
    from _ui_model import fake_run
    from agent_runner import state as S
    from agent_runner.chat_question import ask_of
    fake_run(tmp)
    d = S.C.notes('concepts', 'x').parent
    d.mkdir(parents=True, exist_ok=True)
    (d / 'K17.html').write_text('<h2>A</h2><h2>B</h2>', encoding='utf-8')
    (d / 'K17.url').write_text('https://claude.ai/code/artifact/XAecvis1ifQbbwzNRfGM5x\n', encoding='utf-8')
    a = ask_of('DECIDE: Which icon? [A (recommended) / B] https://claude.ai/artifact/XAecvis1ifQbbwzNRfGM5x') or {}
    eq((a.get('frame'), a.get('concept')), ('concept/K17', 'K17'), 'another form of the same artifact link frames its copy')
    (d / 'K17.url').unlink()
    S.C.done.write_text('# DONE\n\n- [x] **K17** concept: icons; concept page: https://claude.ai/public/artifacts/XAecvis1ifQbbwzNRfGM5x\n',
                        encoding='utf-8')
    a = ask_of('DECIDE: Which icon? [A (recommended) / B] https://claude.ai/artifact/XAecvis1ifQbbwzNRfGM5x') or {}
    eq(a.get('frame'), 'concept/K17', 'no .url: the concept filed with that page frames its copy')
    S.C.done.write_text('# DONE\n', encoding='utf-8')
    a = ask_of('DECIDE: Which icon for K17? [A (recommended) / B] https://claude.ai/artifact/XAecvis1ifQbbwzNRfGM5x') or {}
    eq(a.get('frame'), 'concept/K17', 'no .url and no filed page: the K id in the message frames its copy')
    from agent_runner import page_copy as PC
    with mock.patch.object(PC, 'fetch_page', side_effect=OSError('offline')):  # B1056: no fetched copy either
        a = ask_of('DECIDE: Which icon? [A (recommended) / B] https://claude.ai/artifact/Nothing1') or {}
    eq((a.get('frame'), a.get('page')), (None, 'https://claude.ai/artifact/Nothing1'), 'no copy: the link alone')
    check('no local copy' in S.C.notes("run.log").read_text(encoding="utf-8") if S.C.notes("run.log").exists() else False, 'and run.log says so')


def test_fetched_copy_b1056(tmp: Path) -> None:
    """B1056: a DECIDE naming K27 with a claude.ai link and no copy on disk fetches the page once and frames it."""
    from _ui_model import fake_run
    from agent_runner import page_copy as PC, state as S
    from agent_runner.chat_question import ask_of
    fake_run(tmp)
    PC.FETCHED.clear()
    url = 'https://claude.ai/public/artifacts/LogoBg27'
    with mock.patch.object(PC, 'fetch_page', return_value=b'<h2>A. Court</h2><h2>B. Ball</h2>') as f:
        a = ask_of(f'DECIDE: Which logo background (K27)? [A (recommended) / B] {url}') or {}
        ask_of(f'DECIDE: Which logo background (K27)? [A (recommended) / B] {url}')
    eq((a.get('frame'), a.get('concept')), ('concept/K27', 'K27'), 'no copy on disk: the page is fetched and framed')
    eq(f.call_count, 1, 'fetched once')
    check(S.C.notes('concepts', 'K27.html').is_file(), 'and kept as the concept copy')
    PC.FETCHED.clear()
    with mock.patch.object(PC, 'fetch_page', side_effect=OSError('403')):
        b = ask_of('DECIDE: Which logo (K28)? [A (recommended) / B] https://claude.ai/public/artifacts/Gone28') or {}
    eq((b.get('frame'), b.get('page')), (None, 'https://claude.ai/public/artifacts/Gone28'), 'fetch fails: the link alone')
    check('fetching a local copy failed' in S.C.notes('run.log').read_text(encoding='utf-8'), 'and run.log says so')


def test_page_letters_b1209(tmp: Path) -> None:
    """B1209: an option the page labels 'B. Loop' shows B on the card, wherever it stands; plain letters only when none is given."""
    out = run(tmp, """const h = questionRowsHTML({id: 'u9', question: 'Which icon?', options: [{name: 'B. Loop', rec: true}, {name: 'A. Ring'}, {name: 'Option C: Dot'}]});
      say([...h.matchAll(/class="olt">([^<]*)<[^]*?oname">([^<]*)</g)].map(m => m[1] + ' ' + m[2]), (h.match(/Go with ([A-Z]+)</) || [])[1]);
      const p = questionRowsHTML({id: 'u8', question: 'Which?', options: [{name: 'Loop'}, {name: 'Ring'}]});
      say([...p.matchAll(/class="olt">([^<]*)</g)].map(m => m[1]));""")
    if out is None:
        return
    eq(out[0], [['B Loop', 'A Ring', 'C Dot'], 'B'], "the page's own letters on the rows and on Go with")
    eq(out[1], [['A', 'B']], 'no letters given: by position')
    plan = ''.join((W.PAGE_DIR / f).read_text(encoding='utf-8') for f in ('070-plan.js', '070-plan_need.js', '070-plan_task.js'))
    check('optLabelAt(' in plan[plan.index('function conceptPickHTML'):plan.index('const needPage')], 'Needs you draws the same letters')


def test_vague_b1336(tmp: Path) -> None:
    """B1336: a chat's DECIDE that leans on it/this/both with nothing named is flagged and refused by plan ask; the card
    carries the reply's paragraph just before the DECIDE line."""
    from agent_runner import chat_question as CQ, option_tasks as OT
    for q in ('Are you happy with both?', 'Should I switch it?', 'Do you want this?'):
        check(CQ.vague(q), f'{q!r} is vague', q)
    for q in ('Should agent-runner keep finished task branches for a week?', 'Should iFizBox use the new disc reader for both drives?'):
        eq(CQ.vague(q), '', f'{q!r} names its subject')
    text = 'Intro words.\n\nThe disc reader now uses the fast path and the old\nslow one as a fallback.\n\nDECIDE: Are you happy with both? [Yes (recommended) / No]'
    eq(CQ.lead_paragraph(text), 'The disc reader now uses the fast path and the old slow one as a fallback.', 'the paragraph before DECIDE')
    a = CQ.asks_of(text)[0]
    eq(a.get('context'), CQ.lead_paragraph(text), 'the question carries it')
    check(a.get('vague'), 'and is flagged vague', a)
    import io, contextlib
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        rc = OT.ask_command(['Should I switch it? [Yes (recommended) / No]', '--option', 'Yes', 'B', 'switch the reader', '--files', 'a.py'])
    eq(rc, 3, 'plan ask refuses a vague question')
    check('name the project' in err.getvalue(), 'and says to name it', err.getvalue())


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(f) for f in (test_page_letters_b1209, test_mark, test_send, test_other_question, test_typed, test_command, test_reload, test_talked_about, test_called, test_options_page, test_one_builder, test_need_card, test_concept_pick, test_popup_bar, test_own_letters, test_concept_frame_b1044a, test_fetched_copy_b1056, test_vague_b1336)]))
