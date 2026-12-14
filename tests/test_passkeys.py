"""F525b: device invites and passkeys, with a stubbed authenticator (a P-256 key made here)."""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import secrets
import sys
import tempfile
import threading
from pathlib import Path

from _check import FAILED, check, eq

tmp = Path(tempfile.mkdtemp(prefix='agent-runner-passkeys-'))
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(tmp / 'cfg')

from agent_runner import home as H  # noqa: E402
from agent_runner import passkeys as K  # noqa: E402

RP, ORIGIN = 'runner.example', 'https://runner.example'


class Authenticator:
    """A stand-in for Face ID: one ES256 passkey, signing what it is asked."""

    def __init__(self, rp=RP):
        self.d = secrets.randbelow(K.N - 1) + 1
        self.pub = K.mul(self.d)
        self.cred = secrets.token_bytes(16)
        self.count = 0
        self.rp = rp

    def sign(self, msg: bytes) -> bytes:
        e = int.from_bytes(hashlib.sha256(msg).digest(), 'big')
        while True:
            k = secrets.randbelow(K.N - 1) + 1
            r = K.mul(k)[0] % K.N
            s = pow(k, -1, K.N) * (e + r * self.d) % K.N
            if r and s:
                return K.der_encode(r, s)

    def auth_data(self, attested: bool) -> bytes:
        self.count += 1
        flags = 0x01 | 0x04 | (0x40 if attested else 0)
        out = hashlib.sha256(self.rp.encode()).digest() + bytes([flags]) + self.count.to_bytes(4, 'big')
        if attested:
            key = {1: 2, 3: -7, -1: 1, -2: self.pub[0].to_bytes(32, 'big'), -3: self.pub[1].to_bytes(32, 'big')}
            out += bytes(16) + len(self.cred).to_bytes(2, 'big') + self.cred + K.cbor_encode(key)
        return out

    def create(self, options: dict, origin=ORIGIN) -> tuple[bytes, bytes]:
        cd = json.dumps({'type': 'webauthn.create', 'challenge': options['challenge'], 'origin': origin}).encode()
        att = K.cbor_encode({'fmt': 'none', 'attStmt': {}, 'authData': self.auth_data(True)})
        return cd, att

    def get(self, options: dict, origin=ORIGIN) -> tuple[str, bytes, bytes, bytes]:
        cd = json.dumps({'type': 'webauthn.get', 'challenge': options['challenge'], 'origin': origin}).encode()
        ad = self.auth_data(False)
        return K.b64u(self.cred), cd, ad, self.sign(ad + hashlib.sha256(cd).digest())


def refused(fn, what):
    try:
        fn()
    except K.Refused:
        return check(True, what)
    check(False, what, 'it was taken')


print('the curve: a signature made here verifies, a changed message does not')
a = Authenticator()
sig = a.sign(b'hello')
check(K.verify(a.pub, b'hello', sig), 'a good signature verifies')
check(not K.verify(a.pub, b'hellO', sig), 'a changed message does not')
eq(K.cbor_decode(K.cbor_encode({1: [b'x', -7, 'y', True]}))[0], {1: [b'x', -7, 'y', True]}, 'CBOR round trip')

print('an invite works once, and makes a device that signs in again')
clock = [1000.0]
store = K.Store(tmp / 'p.json', now=lambda: clock[0])
tok = store.invite('Ana\'s iPhone', ['alpha'])
opts = store.invite_options(tok, RP)
eq(opts['rp']['id'], RP, 'the options name the relying party')
dev, cookie = store.register(tok, *a.create(opts), ORIGIN, RP)
eq(store.device(cookie)['name'], 'Ana\'s iPhone', 'the session cookie signs the device in')
refused(lambda: store.invite_options(tok, RP), 'the invite is spent')
refused(lambda: store.register(tok, *a.create(opts), ORIGIN, RP), 'and cannot make a second passkey')
_, again = store.sign_in(*a.get(store.sign_in_options(RP)), ORIGIN, RP)
eq(store.device(again)['id'], dev, 'a passkey sign-in gives the same device a new session')
o = store.sign_in_options(RP)
cid, cd, ad, _ = a.get(o)
refused(lambda: store.sign_in(cid, cd, ad, Authenticator().sign(ad), ORIGIN, RP), 'another key\'s signature is refused')
refused(lambda: store.sign_in(*a.get(store.sign_in_options(RP), 'https://evil.example'), ORIGIN, RP),
        'an answer from another origin is refused')

print('an invite does not work after it expires')
late = store.invite('Late', ['alpha'])
clock[0] += K.INVITE_TTL + 1
refused(lambda: store.invite_options(late, RP), 'an expired invite has no options')
refused(lambda: store.register(late, *Authenticator().create({'challenge': 'x'}), ORIGIN, RP), 'nor makes a passkey')

print('a passkey made for another address is refused')
t2 = store.invite('Other', [])
refused(lambda: store.register(t2, *Authenticator('other.example').create(store.invite_options(t2, RP)), ORIGIN, RP),
        'its relying party hash does not match')

print('a removed device is refused')
check(store.remove(dev), 'remove says it removed the device')
eq(store.device(cookie), None, 'its sessions end')
refused(lambda: store.sign_in(*a.get(store.sign_in_options(RP)), ORIGIN, RP), 'and its passkey signs in no more')

print('over Runner Home: a device sees only what it was given, a removed one is refused')
(tmp / 'alpha').mkdir()
(tmp / 'beta').mkdir()
rows = [{'key': 'alpha', 'name': 'alpha'}, {'key': 'beta', 'name': 'beta'}]
srv = H.HomeServer('HOMETOKEN', 0, '127.0.0.1', roots=lambda: [tmp / 'alpha', tmp / 'beta'], rows=lambda: rows,
                   link=lambda r: None)
threading.Thread(target=srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
port = srv.server_address[1]
HOST = f'127.0.0.1:{port}'
WEB = f'http://{HOST}'


def call(method, path, body=None, cookie='', origin=WEB):
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
    h = {'Host': HOST, 'Origin': origin, 'Content-Type': 'application/json'}
    if cookie:
        h['Cookie'] = f'{K.COOKIE}={cookie}'
    c.request(method, path, json.dumps(body).encode() if body is not None else None, h)
    r = c.getresponse()
    data = r.read()
    c.close()
    try:
        data = json.loads(data)
    except ValueError:
        data = data.decode()
    return r.status, data, r.getheader('Set-Cookie') or ''


from agent_runner import passkey as PK  # noqa: E402

try:
    PK.PASSKEYS_ON = False  # F729a: off, the default
    check(call('POST', '/passkeys/invite?t=HOMETOKEN', {'name': 'x', 'projects': []})[1].get('path') is None,
          'off: no invite made')
    check(call('GET', '/invite/abc')[0] != 200 or 'Make a passkey' not in str(call('GET', '/invite/abc')[1]),
          'off: no passkey page')
    eq(call('GET', '/projects?t=HOMETOKEN')[0], 200, 'off: the token address opens Runner Home')
    PK.PASSKEYS_ON = True
    eq(call('POST', '/passkeys/invite', {'name': 'phone', 'projects': ['alpha']})[0], 403, 'no invite without the key')
    st, got, _ = call('POST', '/passkeys/invite?t=HOMETOKEN', {'name': 'phone', 'projects': ['alpha', 'nope']})
    eq(st, 200, 'the key makes an invite')
    tok = got['path'].rsplit('/', 1)[1]
    st, pagetext, _ = call('GET', got['path'])
    check(st == 200 and 'Make a passkey' in pagetext, 'the invite link opens the passkey page')
    b = Authenticator('127.0.0.1')
    opts = call('POST', '/passkey/options', {'invite': tok})[1]['options']
    cd, att = b.create(opts, WEB)
    st, out, setc = call('POST', '/passkey/register', {'invite': tok, 'client': K.b64u(cd), 'attestation': K.b64u(att)})
    eq(st, 200, 'the passkey is taken')
    check('HttpOnly' in setc and 'SameSite=Strict' in setc and 'Secure' not in setc, 'cookie: HttpOnly, strict, '
          'not Secure over http', setc)
    ck = K.cookie_of(setc.split(';')[0])
    eq(call('POST', '/passkey/register', {'invite': tok, 'client': K.b64u(cd), 'attestation': K.b64u(att)})[0], 403,
       'the invite works once')
    st, got, _ = call('GET', '/projects', cookie=ck)
    eq([r['key'] for r in got['projects']], ['alpha'], 'the device lists only its project')
    eq(call('GET', '/p/beta/', cookie=ck)[0], 403, 'and cannot open another one')
    check(call('GET', '/p/alpha/', cookie=ck)[0] != 403, 'but opens its own')
    eq(call('POST', '/act', {'project': 'beta'}, cookie=ck)[0], 403, 'nor use Home\'s buttons')
    eq(call('POST', '/passkeys?t=x', {}, cookie=ck)[0], 403, 'nor list devices')
    eq(call('GET', '/projects')[0], 403, 'with no cookie nothing opens')
    devs = call('POST', '/passkeys?t=HOMETOKEN', {})[1]['devices']
    eq([(d['name'], d['projects']) for d in devs], [('phone', ['alpha'])], 'Settings lists the device and what it sees')
    eq(call('POST', '/passkeys/remove?t=HOMETOKEN', {'id': devs[0]['id']})[0], 200, 'Settings removes it')
    eq(call('GET', '/projects', cookie=ck)[0], 403, 'a removed device is refused')
finally:
    srv.shutdown()
    srv.server_close()

sys.exit(1 if FAILED else 0)
