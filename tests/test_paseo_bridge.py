"""F922: the Paseo plugin's bridge: Needs you items and concepts as decision cards, answers posted to /act."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402

from agent_runner import paseo_bridge as B  # noqa: E402

CONCEPT = ('<h1>K9 Cards</h1><p>Intro.</p><h2>A: Short</h2><p>One line.</p>'
           '<h2>B: Tall (recommended)</h2><p>Two lines.</p><p>More.</p>')


def snap(copy: str) -> dict:
    return {'needs': [
        {'label': 'DECIDE', 'id': 'F1', 'concept': '', 'title': 'Old lab', 'what': 'w', 'url': '', 'age': '2h',
         'ask_short': 'short ask', 'detail': {'question': 'Remove the old lab?', 'steps': ['s'], 'notes': ['n']},
         'answers': [{'label': 'Keep', 'value': 'Keep'}, {'label': 'Remove', 'value': 'Remove', 'rec': True, 'plus': 'p'}]},
        {'label': 'CONCEPT', 'id': 'K9', 'concept': 'K9', 'title': 'Cards', 'what': '', 'url': '', 'age': '1h',
         'answers': [{'label': 'A: Short', 'value': 'A: Short'}]}],
        'concepts': [{'id': 'K9', 'concept': 'K9', 'title': 'Cards', 'url': '', 'copy': copy},
                     {'id': 'K1', 'concept': 'K1', 'title': 'Old', 'url': '', 'copy': copy, 'history': True}]}


class Fake(BaseHTTPRequestHandler):
    got: list = []

    def log_message(self, *a):
        pass

    def _send(self, d):
        b = json.dumps(d).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        ok = 't=tok' in self.path
        self._send(snap('') if ok and self.path.startswith('/snapshot') else {'ok': False, 'out': 'token'})

    def do_POST(self):
        Fake.got.append((self.path, json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
        self._send({'ok': True, 'said': 'Answered F1'})


def t_cards():
    print('cards: recommended first, concept options in full, answered concepts left out')
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'k9.html').write_text(CONCEPT)
        (Path(d) / '.runner').mkdir()
        (Path(d) / '.runner' / 'web.url').write_text('http://127.0.0.1:1/?t=abc\n')
        got = B.cards(snap(str(Path(d) / 'k9.html')), d)
    eq([c['id'] for c in got], ['F1', 'K9'], 'one card per item; the answered concept K1 is no card')
    eq([a['label'] for a in got[0]['answers']], ['Remove', 'Keep'], 'the recommended answer comes first')
    eq(got[0]['answers'][0]['plus'], 'p', 'an answer keeps its plus line')
    eq(got[0]['question'], 'Remove the old lab?', 'the question is the detail\'s, not the ask line')
    eq([o['name'] for o in got[1]['options']], ['B: Tall (recommended)', 'A: Short'], 'concept options, recommended first')
    eq(got[1]['options'][0]['body'], ['Two lines.', 'More.'], 'a concept option keeps every paragraph')
    eq(got[1]['link'], 'http://127.0.0.1:1/concept/K9?t=abc', 'a concept links to the run page\'s copy')


def t_run_page():
    print('run_page: base and token from web.url; none when the run is not up')
    with tempfile.TemporaryDirectory() as d:
        eq(B.run_page(d), ('', ''), 'no web.url: no run page')
        (Path(d) / '.runner').mkdir()
        (Path(d) / '.runner' / 'web.url').write_text('http://h:8/p/x/?t=T1\n')
        eq(B.run_page(d), ('http://h:8/p/x', 'T1'), 'base without the slash, token from ?t=')
        eq(B.needs([d])['down'][0]['project'], Path(d).name, 'a run page that does not answer is listed as down')


def t_live():
    print('needs and answer against a run page')
    srv = HTTPServer(('127.0.0.1', 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / '.runner').mkdir()
            (Path(d) / '.runner' / 'web.url').write_text(f'http://127.0.0.1:{srv.server_port}/?t=tok\n')
            got = B.needs([d])
            eq(([c['id'] for c in got['cards']], got['down']), (['F1', 'K9'], []), 'the cards come from /snapshot')
            r = B.answer(d, 'F1', 'Remove')
            eq(r, {'ok': True, 'out': 'Answered F1'}, 'answer reports what the run page said')
            path, body = Fake.got[-1]
            check(path.startswith('/act?t=tok'), 'answer posts to /act with the token', path)
            eq(body, {'name': 'answer', 'args': {'tid': 'F1', 'text': 'Remove', 'button': True}}, 'the run page\'s own answer action')
            B.answer(d, 'F1', 'my words', typed=True)
            eq(Fake.got[-1][1]['args']['button'], False, 'words typed go as a reply, not a button')
    finally:
        srv.shutdown()


sys.exit(report([t_cards, t_run_page, t_live]))
