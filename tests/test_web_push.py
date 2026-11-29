"""F524: Web Push: the crypto against its published vectors, a subscription kept, one push for a new need with a
stubbed sender, none while the page is visible, a gone subscription dropped; and the routes on a run's page."""
import json
import tempfile
import urllib.request
from pathlib import Path

from _check import check, eq, report

from agent_runner import web_push as W

# the pieces, against FIPS-197, the GCM paper's test case 2 and RFC 8291's appendix A
eq(W.aes_block(W._expand(bytes(range(16))), bytes.fromhex('00112233445566778899aabbccddeeff')).hex(),
   '69c4e0d86a7b0430d8cdb78070b4c55a', 'AES-128 block')
eq(W.gcm_encrypt(bytes(16), bytes(12), bytes(16)).hex(),
   '0388dace60b6a392f328c2b971b2fe78ab6e47d42cec13bdf53a67b21257bddf', 'AES-GCM')
eq(W.gcm_decrypt(b'k' * 16, b'n' * 12, W.gcm_encrypt(b'k' * 16, b'n' * 12, b'hello there')), b'hello there', 'GCM round trip')
d = int.from_bytes(W.unb64u('yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw'), 'big')
body = W.encrypt(W.unb64u('BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4'),
                 W.unb64u('BTBZMqHH6r4Tts7J_aSIgg'), b'When I grow up, I want to be a watermelon',
                 (d, W.point_bytes(W.mul(d))), W.unb64u('DGv6ra1nlYgDCS1FRnbzlw'))
eq(W.b64u(body), 'DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8w'
   'EqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN', 'RFC 8291 body')
k, pub = W.new_key()
check(W.verify(pub, b'msg', W.sign(k, b'msg')) and not W.verify(pub, b'other', W.sign(k, b'msg')), 'ES256 signs and verifies')
auth = W.vapid('https://web.push.apple.com/abc', k, pub)
t = auth.split('t=')[1].split(',')[0]
head, claims, sig = t.split('.')
check(W.verify(pub, f'{head}.{claims}'.encode(), W.unb64u(sig)), 'the VAPID token is signed by its key')
eq(json.loads(W.unb64u(claims))['aud'], 'https://web.push.apple.com', 'its audience is the push service')

tmp = Path(tempfile.mkdtemp(prefix='ar-push-'))
sent, codes = [], {}


def sender(ep, headers, data):
    sent.append((ep, headers, data))
    return codes.get(ep, 201)


ua_d, ua_pub = W.new_key()
sub = {'endpoint': 'https://push.example/one', 'keys': {'p256dh': W.b64u(ua_pub), 'auth': W.b64u(b'a' * 16)}}
p = W.Pusher(tmp / W.FILE, sender, 'proj')
check(not p.subscribe({'endpoint': 'x'})['ok'], 'a bad subscription is refused')
check(p.subscribe(sub)['ok'], 'a subscription is taken')
p2 = W.Pusher(tmp / W.FILE, sender)
eq([s['endpoint'] for s in p2.data['subs']], ['https://push.example/one'], 'and stored, with the same keys')
eq(p2.public(), p.public(), 'the VAPID key is made once')

snap = {'needs': [{'id': 'F1', 'ask': 'Look at the login'}], 'lately': []}
eq(p.notice(snap), 0, 'the first look pushes nothing')
snap2 = {'needs': snap['needs'] + [{'id': 'B2', 'ask': 'Decide the colour'}], 'lately': []}
eq(p.notice(snap2), 1, 'a new need sends one push')
ep, headers, data = sent[-1]
eq(headers['Content-Encoding'], 'aes128gcm', 'encrypted as aes128gcm')
# decrypt as the device would
salt, as_pub, ct = data[:16], data[21:86], data[86:]
shared = W.mul(ua_d, W.point_of(as_pub))[0].to_bytes(32, 'big')
ikm = W._hmac(W._hmac(b'a' * 16, shared), b'WebPush: info\0' + ua_pub + as_pub + b'\1')
prk = W._hmac(salt, ikm)
plain = W.gcm_decrypt(W._hmac(prk, b'Content-Encoding: aes128gcm\0\1')[:16], W._hmac(prk, b'Content-Encoding: nonce\0\1')[:12], ct)
eq(json.loads(plain[:-1]), {'title': 'proj', 'body': 'Decide the colour', 'hash': 'need-B2'}, 'its line and its item')
eq(p.notice(snap2), 0, 'the same need again: no push')

p.seen(True)
n = len(sent)
eq(p.notice({**snap2, 'lately': [{'id': 'F3', 'kind': 'landed', 'title': 'Done thing'}]}), 0, 'none while the page is visible')
eq(len(sent), n, 'nothing sent')
p.seen(False)
eq(p.notice({**snap2, 'lately': [{'id': 'F3', 'kind': 'landed', 'title': 'x'}, {'id': 'F4', 'kind': 'landed', 'title': 'Y'}]}), 1,
   'a finished task pushes once the page is away')

# F529: a stuck task and a release out push too, the release once (not also as a finished task)
snap3 = {**snap2, 'lately': snap2.get('lately', []), 'needs': snap2['needs'] + [{'id': 'F5', 'label': 'BLOCKED', 'title': 'Login', 'ask': 'Log in again'}]}
eq(p.notice(snap3), 1, 'a stuck task pushes')
check('Stuck: F5 Login' in json.dumps(W.items(snap3)), 'it says it is stuck', W.items(snap3))
snap4 = {**snap3, 'lately': [{'id': 'V1', 'kind': 'landed', 'title': 'Release'}], 'past_releases': [{'id': 'V1', 'title': 'Release 1.2.0'}]}
eq(p.notice(snap4), 1, 'a release out pushes once')
eq(W.items(snap4).get('release-V1'), 'Release 1.2.0 is out', 'it names the version')

codes['https://push.example/one'] = 410
p.notice({**snap2, 'needs': snap2['needs'] + [{'id': 'F9', 'ask': 'new'}]})
eq(p.data['subs'], [], 'a gone subscription is dropped')
eq(json.loads((tmp / W.FILE).read_text())['subs'], [], 'and forgotten on disk')

# the routes on a run's page
from agent_runner import web  # noqa: E402

srv = web.WebServer('tok', 0, '127.0.0.1', snap=lambda: {})
srv._pusher = W.Pusher(tmp / 'route.json', sender)
import threading  # noqa: E402
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{srv.server_address[1]}/'
try:
    js = urllib.request.urlopen(base + 'sw.js?t=tok').read().decode()
    check('notificationclick' in js and 'showNotification' in js, 'the service worker is served')
    key = json.loads(urllib.request.urlopen(base + 'push/key?t=tok').read())
    eq(key['key'], srv._pusher.public(), 'the public key is served')
    check('private' not in json.dumps(key), 'never the private one')
    req = urllib.request.Request(base + 'push/subscribe?t=tok', json.dumps({'subscription': sub}).encode(), method='POST')
    check(json.loads(urllib.request.urlopen(req).read())['ok'], 'subscribe over the page')
    eq(len(srv._pusher.data['subs']), 1, 'kept')
    req = urllib.request.Request(base + 'push/seen?t=tok', b'{"visible": true}', method='POST')
    urllib.request.urlopen(req).read()
    check(srv._pusher.visible(), 'the page says it is in view')
    try:
        urllib.request.urlopen(base + 'push/key')
        check(False, 'no token: refused')
    except urllib.error.HTTPError as e:
        eq(e.code, 403, 'no token: refused')
finally:
    srv.stop()

# F540: run notify pushes one line; with no subscription it says so
nt = tmp / 'notify'
codes.clear()
sent.clear()
got, said = W.notify('B56 landed', [nt / 'none.json'], sender)
check(got == 0 and 'no device has notifications on' in said, 'no subscription: said plainly', said)
p = W.Pusher(nt / 'run.json', sender)
p.subscribe(sub)
got, said = W.notify('B56 landed', [nt / 'run.json', nt / 'none.json'], sender, 'demo')
check(got == 1 and len(sent) == 1 and said == 'Sent to 1 device.', 'one push sent', said)
from agent_runner.guide_control import CONTROL_TOPICS  # noqa: E402
w = CONTROL_TOPICS['watch']
check('notify "<line>"' in w and 'PushNotification' not in w, 'guide watch names run notify', w)

raise SystemExit(report([]))
