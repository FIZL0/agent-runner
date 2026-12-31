"""F873: the Chats search, agent_runner/chat_search.py, its route, and its field in the Chats list.

    python3 tests/test_chat_search.py      (the page part in headless Chromium at phone width; skipped without it)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
import urllib.parse
from pathlib import Path

from _check import check, eq, report

from agent_runner import chat_search as Q  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import fake_repo, get, in_tmp  # noqa: E402


def say(kind: str, text: str, i: int) -> dict:
    if kind == 'you':
        return {'type': 'user', 'uuid': f'u{i}', 'message': {'role': 'user', 'content': text}}
    if kind == 'tool':
        return {'type': 'assistant', 'uuid': f'a{i}', 'message': {'role': 'assistant', 'content': [
            {'type': 'thinking', 'thinking': f'thought {text}'}, {'type': 'tool_use', 'name': 'Bash', 'input': {'command': text}}]}}
    if kind == 'out':
        return {'type': 'user', 'uuid': f'o{i}', 'message': {'role': 'user', 'content': [
            {'type': 'tool_result', 'content': [{'type': 'text', 'text': text}]}]}}
    return {'type': 'assistant', 'uuid': f'a{i}', 'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': text}]}}


def chat(n: int, title: str, lines: list, live_pid: bool = False, when: float = 0.0) -> Path:
    """Chat N named `title` whose transcript holds `lines` ([(kind, text)]); an ended one keeps only its .sid."""
    sid = f'sid-{n}'
    S.C.notes(f'control{n}.title').write_text(f'proj · {n} · {title}\n', encoding='utf-8')
    if live_pid:
        S.C.notes(f'control{n}.pid').write_text(f'1 {sid}', encoding='utf-8')
    else:
        S.C.notes(f'control{n}.sid').write_text(sid + '\n', encoding='utf-8')
    d = S.C.notes('harness-sessions')
    d.mkdir(parents=True, exist_ok=True)
    f = d / f'{sid}.jsonl'
    f.write_text(''.join(json.dumps(say(k, t, i)) + '\n' for i, (k, t) in enumerate(lines)), encoding='utf-8')
    if when:
        os.utime(f, (when, when))
    return f


def names(r: dict) -> list:
    return [h['name'] for h in r['hits']]


def test_matching(tmp: Path) -> None:
    fake_repo(tmp)
    now = time.time()
    chat(2, 'Release notes', [('you', 'how do we ship'), ('say', 'Like this.')], when=now - 100)
    chat(3, 'Plan tidy', [('you', 'Please look at the Release of Friday'), ('say', 'The ZEBRA crossing is fine.'),
                          ('tool', 'grep zebra-in-a-tool'), ('out', 'output with a hippo')], when=now - 50)
    chat(4, 'Other', [('you', 'the zebra and the lion'), ('say', 'nothing')], live_pid=True, when=now - 10)
    eq(Q.search('')['hits'], [], 'no words, no hits')
    eq(names(Q.search('release')), ['c2', 'c3'], 'a title hit first, then text')
    r = Q.search('zebra')
    eq(names(r), ['c4', 'c3'], 'newest first; case ignored')
    h = r['hits'][1]
    check(h['closed'] and h['title'] == 'Plan tidy' and 'ZEBRA crossing' in h['line'] and h['id'] == 'a1:0', 'a hit: title, line, closed, message', h)
    check(h['at'] and abs(h['at'] - (now - 50)) < 2, 'its time', h)
    eq(names(Q.search('lion ZEBRA')), ['c4'], 'several words, any order')
    eq(names(Q.search('zebra friday')), ['c3'], 'the words may be in different messages')
    eq(names(Q.search('hippo')), [], 'no tool output')
    eq(names(Q.search('thought')), [], 'no thinking')
    eq(names(Q.search('zebra-in-a-tool')), [], 'no tool step')
    eq(names(Q.search('wombat')), [], 'no hit')
    S.C.notes('control2.name').write_text(json.dumps({'name': 'My own name', 'was': 'x'}), encoding='utf-8')
    eq([h['title'] for h in Q.search('own')['hits']], ['My own name'], "the person's own name")


def test_fast(tmp: Path) -> None:
    fake_repo(tmp)
    words = 'alpha beta gamma delta epsilon zeta eta theta iota kappa'.split()
    for n in range(2, 152):
        chat(n, f'Chat about {words[n % 10]}', [('you' if i % 2 else 'say', f'line {i} of chat {n}: ' + ' '.join(words) * 3)
                                               for i in range(200)] + [('tool', 'x' * 2000), ('out', 'y' * 4000)] * 20)
    Q.search('kappa')
    t = time.monotonic()
    r = Q.search('theta 77:')
    took = time.monotonic() - t
    eq(names(r), ['c77'], 'it finds the one chat')
    check(took < 0.5, f'an answer over 150 chats once read is under 0.5 s ({took:.3f} s)')
    f = chat(77, 'Chat about theta', [('say', 'now a narwhal')])
    eq(names(Q.search('narwhal')), ['c77'], 'a changed transcript is read again')
    check(str(f) in Q._READ, 'kept read')


def test_route(tmp: Path) -> None:
    fake_repo(tmp)
    chat(5, 'Route test', [('you', 'find <b>&amp; me')])
    token = W.web_token()
    srv = W.serve(token, 0, '127.0.0.1', snap=lambda: {})
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    try:
        code, body = get(f'{base}/chat-search?q={urllib.parse.quote("<b>&amp;")}&t={token}')
        eq((code, names(json.loads(body))), (200, ['c5']), 'the route finds, special characters as typed')
        eq(get(f'{base}/chat-search?q=route')[0], 403, 'only with the token')
    finally:
        srv.stop()


SNAP = {'up': True, 'project': 'p', 'boot': 'b', 'status': [], 'needs': [], 'concepts': [], 'log': [], 'queue': [], 'shelved': [],
        'release_acts': [], 'controls': [], 'releases': [],
        'sessions': [{'name': 'c2', 'state': 'live', 'title': 'p · 2 · Live chat', 'last': 'hi', 'task': ''}]}
HITS = {'ok': True, 'q': 'zebra', 'more': 0, 'hits': [
    {'name': 'c9', 'title': 'An ended chat with a rather long title that goes on and on past the edge', 'at': 0, 'closed': True,
     'id': 'a1:0', 'line': '…the zebra crossing is fine and this line is long enough to be cut at the edge of a phone screen…'},
    {'name': 'c2', 'title': 'Live chat', 'at': 0, 'closed': False, 'id': '', 'line': 'zebra'}]}

STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap), HITS = JSON.parse(document.currentScript.dataset.hits), asked = [], posts = [];
window.fetch = async (u, o) => {
  if (String(u).includes('chat-search')) { asked.push(String(u)); const q = decodeURIComponent(String(u).match(/q=([^&]*)/)[1]);
    return {ok: true, status: 200, json: async () => q === 'zebra' ? HITS : {ok: true, q, hits: [], more: 0}} }
  if (String(u).includes('act') && o && o.body) { const b = JSON.parse(o.body); posts.push([b.name, b.args]); return {ok: true, status: 200, json: async () => ({ok: true, out: 'said'})} }
  if (String(u).includes('snapshot')) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))};
  return new Promise(() => {}) };
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s);
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE))); S.drawer = true; render(true); await wait();
    if (typeof chatsOpen === 'function' && !chatsOpen() && one('[data-chatsfold]')) { one('[data-chatsfold]').click(); await wait() }
    const f = one('[data-f="chatq"]'); out.field = !!f;
    const type = async v => { const f = one('[data-f="chatq"]'); f.value = v; f.dispatchEvent(new Event('input', {bubbles: true})); await wait(400) };
    await type('zebra');
    const side = one('#sidein');
    out.rows = [...side.querySelectorAll('.chathit')].map(b => [b.dataset.thread, b.textContent]);
    out.wide = [...side.querySelectorAll('.chathit')].map(b => b.getBoundingClientRect().right <= window.innerWidth + 0.5);
    out.sideways = document.documentElement.scrollWidth > window.innerWidth;
    out.asked = asked.slice();
    await type('wombat'); out.none = side.textContent.includes('No chat matches.'); out.noneText = side.textContent.slice(0, 400) + JSON.stringify([S.f.chatq, chatFindState(), S.drawer]);
    await type('zebra'); document.startViewTransition = undefined;  // headless runs no view transition's callback
    const hit = one('.chathit[data-thread="c9"]'); out.hit = !!hit; hit.click(); out.t0 = S.thread; await wait(1000);
    out.thread = S.thread; out.goto = HX.goto ? [HX.goto.n, HX.goto.id] : null; out.hitid = hit.dataset.hitid;
    out.liveid = (one('.chathit[data-thread="c2"]') || {dataset: {}}).dataset.hitid || '';
    const pg = [[{kind: 'you', id: 'u:0', text: 'hello'}, {kind: 'say', id: 'u:1', text: 'one\ntwo'}], [{kind: 'you', id: 'u:2', text: 'zebra'}]];
    out.seek = [pastSeekAt(pg, 'u:0', 80, new Set()), pastSeekAt(pg, 'u:2', 80, new Set()) > pastSeekAt(pg, 'u:1', 80, new Set()), pastSeekAt(pg, 'nope', 80, new Set())];
    one('[data-chatqclear]') && one('[data-chatqclear]').click(); await wait();
    out.cleared = !one('.chathit') && !!one('[data-thread="c2"]');
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_page(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    at = lambda d: json.dumps(d).replace('&', '&amp;').replace('"', '&quot;')  # noqa: E731
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{at(SNAP)}" data-hits="{at(HITS)}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'find.html'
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
    check(o['field'], 'the Chats list has Find a chat')
    eq([n for n, _ in o['rows']], ['c9', 'c2'], 'the hits, in the order the server gave')
    check('closed' in o['rows'][0][1] and 'zebra crossing' in o['rows'][0][1], 'a hit says closed and the line', o['rows'])
    check(all(o['wide']) and not o['sideways'], 'nothing goes past the edge at 390 px', o)
    check(any('chat-search?q=zebra' in a for a in o['asked']), 'the server is asked', o['asked'])
    check(o['none'], 'no hit says so', o.get('noneText'))
    eq([o['thread'], o.get('hit'), o.get('t0')], ['c9', True, 'c9'], 'a tap opens the chat')
    eq([o['hitid'], o['liveid']], ['a1:0', ''], 'a hit on a message names its entry; a title hit none')
    check(o['goto'] in (['c9', 'a1:0'], None), 'the tap leaves where to scroll to', o['goto'])
    eq([o['seek'][0], o['seek'][1], o['seek'][2]], [0, True, -1], 'the line a message starts at, in the history')
    check(o['cleared'], 'Clear brings the chats back')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_matching), in_tmp(test_fast), in_tmp(test_route), in_tmp(test_page)]))
