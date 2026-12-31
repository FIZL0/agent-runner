"""F524: Runner Home's own Web Push: it serves the service worker and the key, keeps a subscription, pushes once for a
new need in a project with a stubbed sender, opening that project's app, and the page shows Notifications on Home."""
import json
import os
import tempfile
import urllib.request
from pathlib import Path

tmp = Path(tempfile.mkdtemp(prefix='ar-push-home-'))
import atexit  # noqa: E402
import shutil  # noqa: E402
atexit.register(shutil.rmtree, tmp, True)  # B1346: leaked folders ran /tmp out of inodes
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(tmp / 'cfg')

from _check import check, eq, report  # noqa: E402

from agent_runner import home as H  # noqa: E402
from agent_runner import web_push as W  # noqa: E402

alpha = tmp / 'alpha'
alpha.mkdir()
srv = H.serve_home('HT', 0, '127.0.0.1', roots=lambda: [alpha], rows=lambda: [], link=lambda r: None)
base = f'http://127.0.0.1:{srv.server_address[1]}'


def get(p):
    with urllib.request.urlopen(base + p, timeout=10) as r:
        return r.read()


def post(p, o):
    req = urllib.request.Request(base + p, data=json.dumps(o).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


try:
    check(b'notificationclick' in get('/sw.js?t=HT'), 'Home serves the service worker')
    key = json.loads(get('/push/key?t=HT'))
    check(key['ok'] and len(W.unb64u(key['key'])) == 65, 'Home serves its public key')
    check((tmp / 'cfg' / f'home-{W.FILE}').exists(), 'its keys are kept in its config dir')
    k, pub = W.new_key()
    sub = {'endpoint': 'https://push.example/abc', 'keys': {'p256dh': W.b64u(W.point_bytes(W.mul(k))),
                                                             'auth': W.b64u(b'a' * 16)}}
    check(post('/push/subscribe?t=HT', {'subscription': sub})['ok'], 'a subscription is kept')
    p = srv.pusher()
    eq(len(p.data['subs']), 1, 'one subscription stored')
    sent = []
    p.sender = lambda ep, h, d: sent.append((ep, d)) or 201
    key_a = next(iter(H.keys([alpha])))
    eq(W.notice_projects(p, {key_a: {'needs': []}}), 0, 'no push on a first look')
    snap = {'needs': [{'id': 'F1', 'ask': 'Pick a colour'}]}
    eq(W.notice_projects(p, {key_a: snap}), 1, 'a new need sends one push')
    eq(W.notice_projects(p, {key_a: snap}), 0, 'not again')
    check(sent and sent[0][0] == sub['endpoint'], 'it went to the subscription')
    post('/push/seen?t=HT', {'visible': True})
    eq(W.notice_projects(p, {key_a: {'needs': [{'id': 'F2', 'ask': 'x'}]}}), 0, 'none while Home is visible')
    p.seen(False)
    got = []
    p.send = lambda payload: got.append(payload) or 1
    W.notice_projects(p, {key_a: {'needs': [{'id': 'F2', 'ask': 'x'}, {'id': 'F3', 'ask': 'Say yes'}]}})
    eq(got and got[0]['url'], f'p/{key_a}/', "the push opens the item in its project's app")
    eq(got and got[0]['hash'], 'need-F3', 'on its item')
    check("nd.url" in W.SW_JS, 'the service worker opens the url a push names')
    js = (Path(H.__file__).parent / 'page' / '125-push.js').read_text()
    check('if(HOME_PAGE)return' not in js, 'Notifications show on Runner Home too')
finally:
    srv.shutdown()
    srv.server_close()
raise SystemExit(report([]))