"""F528: passkey sign-in: a fake authenticator registers a passkey and signs in with it, through the server's WebAuthn
checks; a wrong signature, another site, an old challenge, a wrong origin and an unknown passkey are refused; and the
routes on a run's page (sign-in page with no token, the token handed back, registering needs the token)."""
import hashlib
import json
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

from _check import check, eq, report

from agent_runner import passkey as K
from agent_runner import web_push as W


def enc(v) -> bytes:
    """A small CBOR encoder, for the fake authenticator."""
    def head(major, n):
        if n < 24:
            return bytes([major << 5 | n])
        for info, size in ((24, 1), (25, 2), (26, 4)):
            if n < 1 << (8 * size):
                return bytes([major << 5 | info]) + n.to_bytes(size, 'big')
    if isinstance(v, int):
        return head(0, v) if v >= 0 else head(1, -1 - v)
    if isinstance(v, bytes):
        return head(2, len(v)) + v
    if isinstance(v, str):
        return head(3, len(v.encode())) + v.encode()
    if isinstance(v, dict):
        return head(5, len(v)) + b''.join(enc(a) + enc(b) for a, b in v.items())
    raise TypeError(v)


def der(rs: bytes) -> bytes:
    def i(b):
        b = b.lstrip(b'\0') or b'\0'
        return b'\x02' + bytes([len(b) + (b[0] >= 0x80)]) + (b'\0' if b[0] >= 0x80 else b'') + b
    body = i(rs[:32]) + i(rs[32:])
    return b'\x30' + bytes([len(body)]) + body


class Device:
    def __init__(self, rp='box.ts.net'):
        self.rp, (self.d, self.pub), self.cid, self.count = rp, W.new_key(), b'cred-' + rp.encode(), 0

    def client(self, kind, challenge, origin=None):
        return json.dumps({'type': f'webauthn.{kind}', 'challenge': challenge, 'origin': origin or f'https://{self.rp}'}).encode()

    def create(self, opts, origin=None):
        cose = {1: 2, 3: -7, -1: 1, -2: self.pub[1:33], -3: self.pub[33:]}
        ad = (hashlib.sha256(self.rp.encode()).digest() + bytes([0x45]) + (0).to_bytes(4, 'big') + bytes(16)
              + len(self.cid).to_bytes(2, 'big') + self.cid + enc(cose))
        return {'clientDataJSON': W.b64u(self.client('create', opts['challenge'], origin)),
                'attestationObject': W.b64u(enc({'fmt': 'none', 'attStmt': {}, 'authData': ad}))}

    def get(self, opts, rp=None, bad=False):
        self.count += 1
        cd = self.client('get', opts['challenge'])
        ad = hashlib.sha256((rp or self.rp).encode()).digest() + bytes([0x05]) + self.count.to_bytes(4, 'big')
        sig = W.sign(self.d, ad + hashlib.sha256(cd).digest())
        if bad:
            sig = W.sign(self.d, b'something else')
        return {'id': W.b64u(self.cid), 'clientDataJSON': W.b64u(cd), 'authenticatorData': W.b64u(ad),
                'signature': W.b64u(der(sig))}


tmp = Path(tempfile.mkdtemp(prefix='ar-passkey-'))
keys, dev, rp = K.Passkeys(tmp / K.FILE), Device(), 'box.ts.net'
opts = keys.register_options(rp, 'proj')
eq(opts['pubKeyCredParams'], [{'type': 'public-key', 'alg': -7}], 'asks for an ES256 passkey')
check(keys.register(rp, dev.create(opts))['ok'], 'a passkey is registered')
eq(len(json.loads((tmp / K.FILE).read_text())['keys']), 1, 'kept on disk')
check(not keys.register(rp, dev.create(opts))['ok'], 'a used challenge is refused')
check(not keys.register(rp, dev.create(keys.register_options(rp, 'p'), 'http://box.ts.net'))['ok'], 'not https: refused')

o = keys.signin_options(rp)
eq([c['id'] for c in o['allowCredentials']], [W.b64u(dev.cid)], 'sign-in lists the kept passkey')
check(keys.signin(rp, dev.get(o)), 'signs in with the passkey')
check(not keys.signin(rp, dev.get(o)), 'the same challenge twice: refused')
check(not keys.signin(rp, dev.get(keys.signin_options(rp), bad=True)), 'a bad signature: refused')
check(not keys.signin(rp, dev.get(keys.signin_options(rp), rp='evil.example')), 'another site: refused')
check(not keys.signin(rp, Device().get(keys.signin_options(rp)) | {'id': 'nope'}), 'an unknown passkey: refused')
other = Device()
other.cid = dev.cid  # a different key under the kept id
check(not keys.signin(rp, other.get(keys.signin_options(rp))), 'a key that is not the kept one: refused')
check(not keys.signin(rp, {'id': W.b64u(dev.cid), 'clientDataJSON': 'x'}), 'a broken answer: refused')
dev.count = 0
check(not keys.signin(rp, dev.get(keys.signin_options(rp))), 'a counter going back: refused')
eq(K.Passkeys(tmp / K.FILE).data['keys'][0]['count'], 1, 'its counter is kept')

# the routes on a run's page
from agent_runner import web  # noqa: E402

srv = web.WebServer('tok', 0, '127.0.0.1', snap=lambda: {})
srv._passkeys = K.Passkeys(tmp / 'route.json')
threading.Thread(target=srv.serve_forever, daemon=True).start()
port = srv.server_address[1]
base = f'http://127.0.0.1:{port}/'
dev2 = Device('127.0.0.1')


def call(path, body=None):
    req = urllib.request.Request(base + path, None if body is None else json.dumps(body).encode(),
                                 method='GET' if body is None else 'POST')
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


try:
    K.PASSKEYS_ON = False  # F729a: off, the default: no passkey routes, no sign-in page, the token is enough
    check(call('')[0] == 403 and b'Sign in with a passkey' not in call('')[1], 'off: no sign-in page')
    eq(call('passkey/signin')[0], 403, 'off: no passkey sign-in')
    check(b'Sign in with a passkey' not in call('passkey/register?t=tok')[1], 'off: no passkey register options')
    eq(call('passkey/signin', {})[0] in (403, 404, 405), True, 'off: posting a passkey is not answered')
    eq(call('?t=tok')[0], 200, 'off: the token address opens the page')
    K.PASSKEYS_ON = True
    code, page = call('')
    check(code == 403 and b'Sign in with a passkey' in page, 'no token: the sign-in page')
    eq(call('passkey/register')[0], 403, 'registering needs the token')
    eq(call('passkey/register', {})[0], 403, 'keeping one needs the token too')
    o = json.loads(call('passkey/register?t=tok')[1])
    eq(o['rp']['id'], '127.0.0.1', 'the passkey is for the address it was opened at')
    check(json.loads(call('passkey/register?t=tok', dev2.create(o))[1])['ok'], 'registered over the page')
    o = json.loads(call('passkey/signin')[1])
    code, got = call('passkey/signin', dev2.get(o))
    eq((code, json.loads(got)['url']), (200, '/?t=tok'), 'signed in: the page gets its token')
    code, got = call('passkey/signin', dev2.get(json.loads(call('passkey/signin')[1]), bad=True))
    check(code == 403 and 'tok' not in got.decode(), 'a bad one: refused, no token')
    eq(call('?t=tok')[0], 200, 'the token link keeps working')
finally:
    srv.stop()

raise SystemExit(report([]))
