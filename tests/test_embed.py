"""F631: the Add task button any site can show (agent_runner/embed.py): connect once, add, frame, review."""
from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from _check import check, eq, git, has, report

from agent_runner import embed

TMP = Path(tempfile.mkdtemp(prefix='embed-test-'))
TOKEN = 'tok'
SITE = 'https://dash.example.com'


class FakeRun:
    def __init__(self):
        self.todo, self.added, self.dropped = [], [], []
        self.n = 0

    def store(self):
        return TMP / 'embed.json'

    def root(self):
        return TMP / 'repo'

    def name(self):
        return 'repo'

    def lines(self):
        return self.todo, []

    def add(self, kind, text):
        self.n += 1
        tid = f'{kind}{self.n}'
        self.added.append((kind, text))
        self.todo.append(f'- [ ] **{tid}** {text}')
        return {'ok': True, 'out': f'added {tid}'}

    def drop(self, tid, why):
        self.dropped.append(tid)
        return {'ok': True, 'out': 'dropped'}


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def allowed(self):
        return (parse_qs(urlsplit(self.path).query).get('t') or [''])[0] == TOKEN

    def go(self, m):
        if not embed.route(self, m, urlsplit(self.path).path):
            self.send_response(404)
            self.send_header('Content-Length', '0')
            self.end_headers()

    def do_GET(self):
        self.go('GET')

    def do_POST(self):
        self.go('POST')

    def do_OPTIONS(self):
        self.go('OPTIONS')


def req(port, method, path, body=None, headers=None):
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
    data = json.dumps(body).encode() if body is not None else None
    c.request(method, path, body=data, headers=headers or {})
    r = c.getresponse()
    out = r.read().decode()
    c.close()
    return r.status, dict(r.getheaders()), out


def test_repo_names():
    eq(embed.norm_repo('git@github.com:Acme/app.git'), 'github.com/acme/app', 'scp-style git URL')
    eq(embed.norm_repo('https://github.com/acme/app/'), 'github.com/acme/app', 'https URL')
    eq(embed.norm_repo('ssh://git@github.com/acme/app.git'), 'github.com/acme/app', 'ssh URL')


def test_flow():
    repo = TMP / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q')
    git(repo, 'remote', 'add', 'origin', 'git@github.com:acme/app.git')
    fake = FakeRun()
    embed.RUN[0] = fake
    srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    p = srv.server_address[1]
    try:
        add = {'repo': 'https://github.com/acme/app', 'text': 'Fix the button', 'kind': 'B'}
        s, h, out = req(p, 'POST', '/embed/task', add, {'Origin': SITE})
        eq(s, 403, 'a site not approved cannot add a task')
        check(not fake.added, 'nothing was queued for it')
        s, _, out = req(p, 'GET', f'/embed/connect?origin={SITE}')
        eq(s, 403, 'connect needs the run page key')
        s, _, out = req(p, 'GET', f'/embed/connect?origin={SITE}&t={TOKEN}')
        has(out, 'Let https://dash.example.com add tasks to repo', 'the connect page names the site and project')
        s, _, _ = req(p, 'POST', f'/embed/approve?t={TOKEN}', {'origin': SITE},
                      {'Content-Type': 'text/plain', 'Sec-Fetch-Site': 'cross-site'})
        eq(s, 403, 'a cross-site form cannot approve a site')
        s, _, _ = req(p, 'POST', f'/embed/approve?t={TOKEN}', {'origin': SITE}, {'Content-Type': 'application/json'})
        eq(s, 200, 'the person approves the site')
        s, h, _ = req(p, 'OPTIONS', '/embed/task', None, {'Origin': SITE})
        eq((s, h.get('Access-Control-Allow-Origin')), (204, SITE), 'the preflight names the approved site')
        s, h, _ = req(p, 'OPTIONS', '/embed/task', None, {'Origin': 'https://evil.example'})
        check(s == 403 and 'Access-Control-Allow-Origin' not in h, 'another site gets no CORS')
        s, _, out = req(p, 'POST', '/embed/task', {**add, 'repo': 'git@github.com:acme/other.git'}, {'Origin': SITE})
        eq(s, 404, 'a repo this runner does not have is refused')
        s, h, out = req(p, 'POST', '/embed/task?base=/p/app/', add, {'Origin': SITE})
        d = json.loads(out)
        eq((s, d['id'], fake.added), (200, 'B1', [('B', 'Fix the button')]), 'the approved site adds a task')
        eq(h.get('Access-Control-Allow-Origin'), SITE, 'its answer is readable by that site only')
        check(d['url'].startswith('/p/app/embed/task/B1?k='), 'the frame address goes through Runner Home', d['url'])
        key = d['key']
        s, _, _ = req(p, 'GET', '/embed/task/B1?k=wrong')
        eq(s, 403, 'a wrong key opens nothing')
        s, h, out = req(p, 'GET', f'/embed/task/B1?k={key}')
        eq(h.get('Content-Security-Policy'), f'frame-ancestors {SITE}', 'only the approved site may frame it')
        has(out, 'Ask for changes', 'the frame holds the review')
        st = json.loads(req(p, 'GET', f'/embed/task/B1/state?k={key}')[2])
        eq((st['state'], st['title']), ('queued', 'Fix the button'), 'progress: queued')
        fake.todo[0] = fake.todo[0].replace('[ ]', '[~]')
        eq(json.loads(req(p, 'GET', f'/embed/task/B1/state?k={key}')[2])['state'], 'running', 'progress: running')
        fake.todo[0] = fake.todo[0].replace('[~]', '[x]')
        eq(json.loads(req(p, 'GET', f'/embed/task/B1/state?k={key}')[2])['state'], 'finished', 'progress: finished')
        s, _, _ = req(p, 'POST', f'/embed/task/B1/review?k={key}', {'verdict': 'changes'})
        eq(s, 400, 'ask for changes needs what to change')
        s, _, out = req(p, 'POST', f'/embed/task/B1/review?k={key}', {'verdict': 'changes', 'note': 'blue, not red'})
        eq((s, json.loads(out)['follow_up']), (200, 'B2'), 'ask for changes queues a follow-up')
        eq(fake.added[-1], ('B', 'Changes to B1: blue, not red'), 'the follow-up says what to change')
        st = json.loads(req(p, 'GET', f'/embed/task/B1/state?k={key}')[2])
        eq((st['verdict'], st['note']), ('changes', 'blue, not red'), 'the verdict is kept')
        key2 = json.loads(req(p, 'POST', '/embed/task', add, {'Origin': SITE})[2])['key']
        s, _, _ = req(p, 'GET', f'/embed/task/B1/state?k={key2}')
        eq(s, 403, 'a key opens its own task only')
        req(p, 'POST', '/embed/task/B3/review?k=' + key2, {'verdict': 'drop'})
        eq(fake.dropped, ['B3'], 'drop drops a queued task')
        req(p, 'POST', f'/embed/approve?t={TOKEN}', {'origin': SITE, 'repo': 'git@github.com:acme/other.git'},
            {'Content-Type': 'application/json'})
        eq(req(p, 'POST', '/embed/task', add, {'Origin': SITE})[0], 403, 'a site approved for one repo adds to no other')
    finally:
        srv.shutdown()
        embed.RUN[0] = None


sys.exit(report([test_repo_names, test_flow]))
