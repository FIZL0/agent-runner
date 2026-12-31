"""F874: Search deeper under the Chats search: agent_runner/chat_search_deep.py and its part of the page.

    python3 tests/test_chat_search_deep.py      (the page part in headless Chromium at phone width; skipped without it)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from pathlib import Path

from _check import check, eq, report

from agent_runner import chat_search as Q  # noqa: E402
from agent_runner import chat_search_deep as D  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import fake_repo, in_tmp  # noqa: E402
from test_chat_search import STUB, chat  # noqa: E402


def test_start(tmp: Path) -> None:
    fake_repo(tmp)
    chat(2, 'Release notes', [('you', 'how do we ship the zebra'), ('say', 'Like this.')])
    chat(3, 'Colours', [('you', 'the blue theme'), ('say', 'Done.')])
    started = []
    real = U.new_control
    U.new_control = lambda ask, wait=True: started.append((ask, wait)) or {'ok': True, 'out': 'control 9 started', 'name': 'c9'}
    try:
        check(U.ACTIONS.get('chat_search_deep') is D.deep_start, 'Search deeper is a page action')
        eq(D.deep_start('  ')['ok'], False, 'no words: nothing starts')
        r = D.deep_start('that  talk about  stripes')
        check(r['ok'], 'it starts', r)
        eq(len(started), 1, 'one session')
        ask = started[0][0]
        check(ask.startswith(D.DEEP_HEAD) and 'that talk about stripes' in ask, 'with the typed words', ask[:200])
        eq(started[0][1], False, 'without waiting for it')
        check('Never resume' in ask and 'subagent' not in ask, 'it resumes nothing; no subagent asked for')
        # F916: the session itself runs on the cheapest model, and a resume keeps it
        from agent_runner import control as K
        eq(K.control_model(7, ask), D.DEEP_MODEL, 'a search session starts on the cheap model')
        eq(K.control_model(7, '', resume=True), D.DEEP_MODEL, 'and resumes on it')
        check(K.control_model(7, 'hello') != D.DEEP_MODEL, 'a new chat on that number gets the usual model')
        check(K.control_model(7, '', resume=True) != D.DEEP_MODEL, 'and keeps it on resume')
        check(D.DEEP_MODEL in K.control_argv(8, 'sid8', False, ask), 'the command line names it')
        r2 = D.deep_start('That talk about stripes')
        check(r2.get('already'), 'a second tap for the same words starts none', r2)
        eq(len(started), 1, 'still one session')
        lst = json.loads(S.C.notes('chat-deep', f'{D.key_of("that talk about stripes")}.chats.json').read_text())
        eq(sorted(c['name'] for c in lst), ['c2', 'c3'], 'the list it reads has every chat')
        check(all(c['title'] and 'transcript' in c for c in lst), 'with titles and transcripts')
        eq(D.deep_answer('that talk about stripes')['state'], 'running', 'running until it answers')
        eq(D.deep_answer('other words'), {}, 'no search for other words')
        # its answer: picks become the chats' titles and dates; an unknown chat is dropped
        ans = S.C.notes('chat-deep', f'{D.key_of("that talk about stripes")}.answer.json')
        ans.write_text(json.dumps({'picks': [{'name': 'c3', 'why': 'the theme talk'}, {'name': 'c44', 'why': 'x'},
                                             {'name': 'c2', 'why': 'zebra stripes'}], 'question': ''}))
        a = Q.search('that talk about stripes')['deep']
        eq([a['state'], [p['name'] for p in a['picks']], a['picks'][0]['title'], a['picks'][0]['why'], a['name']],
           ['done', ['c3', 'c2'], 'Colours', 'the theme talk', 'c9'], 'the answer, in the search\'s answer')
        check(a['picks'][0]['at'] > 0, 'with a date')
        # once answered the same words may start again
        D.deep_start('that talk about stripes')
        eq(len(started), 2, 'a new search once the last one answered')
        # the search session itself is never a hit, nor in a later list
        chat(9, 'Search deeper', [('you', D.deep_text('zebra', '/x', '/y')), ('say', 'zebra c2')])
        eq([h['name'] for h in Q.search('zebra')['hits']], ['c2'], 'a deep search session is left out of later searches')
        check('c9' not in [c['name'] for c in D.chat_list()], 'and out of the list the next one reads')
    finally:
        U.new_control = real


def test_stale(tmp: Path) -> None:
    fake_repo(tmp)
    started = []
    real = U.new_control
    U.new_control = lambda ask, wait=True: started.append(ask) or {'ok': True, 'out': '', 'name': ''}
    try:
        D.deep_start('lost words')
        mark = S.C.notes('chat-deep', f'{D.key_of("lost words")}.json')
        mark.write_text(json.dumps({'q': 'lost words', 'at': time.time() - D.STALE - 5, 'name': ''}))
        eq(D.deep_answer('lost words')['state'], 'stale', 'an old search with no answer is stale')
        D.deep_start('lost words')
        eq(len(started), 2, 'and may start again')
    finally:
        U.new_control = real


SNAP = {'up': True, 'project': 'p', 'boot': 'b', 'status': [], 'needs': [], 'concepts': [], 'log': [], 'queue': [], 'shelved': [],
        'release_acts': [], 'controls': [], 'releases': [],
        'sessions': [{'name': 'c2', 'state': 'live', 'title': 'p · 2 · Live chat', 'last': 'hi', 'task': ''}]}
HITS = {'ok': True, 'q': 'zebra', 'more': 0, 'deep': {}, 'hits': [
    {'name': 'c2', 'title': 'Live chat', 'at': 0, 'closed': False, 'id': '', 'line': 'zebra'}]}
PICKED = {'ok': True, 'q': 'stripes', 'more': 0, 'hits': [], 'deep': {'state': 'done', 'name': 'c9', 'question': '', 'picks': [
    {'name': 'c7', 'title': 'The stripes talk', 'at': 1700000000, 'why': 'about zebra stripes'},
    {'name': 'c5', 'title': 'Colours', 'at': 1700000000, 'why': 'the theme'}]}}

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s);
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE))); S.drawer = true; render(true); await wait();
    if (typeof chatsOpen === 'function' && !chatsOpen() && one('[data-chatsfold]')) { one('[data-chatsfold]').click(); await wait() }
    const type = async v => { const f = one('[data-f="chatq"]'); f.value = v; f.dispatchEvent(new Event('input', {bubbles: true})); await wait(400) };
    await type('zebra');
    const b = one('[data-chatdeep]'); out.under = !!b && !b.classList.contains('acc');
    out.after = !!b && !!one('.chathit') && (one('.chathit').compareDocumentPosition(b) & 4) > 0;
    await type('wombat');
    const m = one('[data-chatdeep]'); out.main = !!m && m.classList.contains('acc');
    m.click(); await wait(50); const again = one('[data-chatdeep]'); if (again) again.click(); m.click(); await wait(300);
    out.posts = posts.filter(p => p[0] === 'chat_search_deep');
    out.running = document.querySelector('#sidein').textContent.includes('Searching deeper');
    out.sideways = document.documentElement.scrollWidth > window.innerWidth;
    await type('stripes');
    out.picks = [...document.querySelectorAll('.chatpick')].map(x => [x.dataset.thread, x.textContent]);
    document.startViewTransition = undefined;
    one('.chatpick[data-thread="c5"]').click(); await wait(500); out.thread = S.thread;
    out.wrote = posts.filter(p => /chat_to|quick_ask|new_control/.test(p[0])).map(p => p[0]);
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_page(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    stub = STUB.replace("q === 'zebra' ? HITS :", "q === 'zebra' ? HITS : q === 'stripes' ? PICKED :")
    stub = stub.replace('asked = []', 'asked = [], PICKED = JSON.parse(document.currentScript.dataset.picked)')
    html = W.page_html().decode()
    at = lambda d: json.dumps(d).replace('&', '&amp;').replace('"', '&quot;')  # noqa: E731
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + stub.replace(
        '<script>', f'<script data-snap="{at(SNAP)}" data-hits="{at(HITS)}" data-picked="{at(PICKED)}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'deep.html'
    f.write_text(html, encoding='utf-8')
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=390,844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=15000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    if 'error' in o:
        return
    check(o['under'] and o['after'], 'Search deeper is below the hits', o)
    check(o['main'], 'and the main action with no hit', o)
    eq(o['posts'], [['chat_search_deep', {'words': 'wombat'}]], 'a tap starts one search with the typed words; a double tap no second')
    check(o['running'], 'it says it is searching')
    check(not o['sideways'], 'nothing goes past the edge at 390 px')
    eq([p[0] for p in o['picks']], ['c7', 'c5'], 'its picks are buttons')
    check('about zebra stripes' in o['picks'][0][1], 'with why it fits', o['picks'])
    eq(o['thread'], 'c5', 'a pick opens that chat')
    eq(o['wrote'], [], 'nothing is written in a chat')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_start), in_tmp(test_stale), in_tmp(test_page)]))
