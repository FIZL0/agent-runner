"""F525b: device invites and passkeys for Runner Home.

A person with Home's key makes a one-time invite (`invite`): a link good for INVITE_TTL seconds, naming the projects
(runs) the device may see. Opening it on the device makes a WebAuthn passkey there (Face ID, Touch ID, Android's screen
lock), which `register` checks; the device then signs in by a session cookie (HttpOnly, SameSite=Strict, Secure over
https). A device sees only the projects it was given (`sees`); `remove` takes one device away, its sessions with it.

Only ES256 passkeys (what every platform authenticator makes) and the "none" attestation are taken: who made the
passkey matters less here than the one-time invite. Passkeys need a secure context: https, or localhost.

Kept in one JSON file (Home's config folder, passkeys.json): invites by the hash of their token, devices with their
public keys, sessions by the hash of their cookie. Standard library only: CBOR and P-256 are done here.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

INVITE_TTL = 15 * 60          # s an invite link works
CHALLENGE_TTL = 5 * 60        # s a sign-in challenge works
SESSION_TTL = 90 * 24 * 3600  # s a device stays signed in
COOKIE = 'ar_device'
FILE = 'passkeys.json'

_lock = threading.Lock()


class Refused(Exception):
    """Why a passkey step is refused, in words a person may read."""


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode()


def unb64u(s: str) -> bytes:
    s = str(s)
    return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


# --- CBOR (the subset WebAuthn uses) ------------------------------------------------------------------------------

def cbor_decode(data: bytes, i: int = 0):
    """(value, next index)."""
    ib = data[i]
    major, info = ib >> 5, ib & 31
    i += 1
    if info < 24:
        n = info
    elif info in (24, 25, 26, 27):
        size = 1 << (info - 24)
        n = int.from_bytes(data[i:i + size], 'big')
        i += size
    else:
        raise ValueError('indefinite CBOR lengths are not taken')
    if major == 0:
        return n, i
    if major == 1:
        return -1 - n, i
    if major in (2, 3):
        raw = data[i:i + n]
        if len(raw) != n:
            raise ValueError('CBOR string cut short')
        return (raw if major == 2 else raw.decode()), i + n
    if major == 4:
        out = []
        for _ in range(n):
            v, i = cbor_decode(data, i)
            out.append(v)
        return out, i
    if major == 5:
        m = {}
        for _ in range(n):
            k, i = cbor_decode(data, i)
            m[k], i = cbor_decode(data, i)
        return m, i
    if major == 7:
        return {20: False, 21: True, 22: None}.get(info), i
    raise ValueError('CBOR tags are not taken')


def cbor_encode(v) -> bytes:
    def head(major: int, n: int) -> bytes:
        if n < 24:
            return bytes([major << 5 | n])
        for info, size in ((24, 1), (25, 2), (26, 4), (27, 8)):
            if n < 1 << (8 * size):
                return bytes([major << 5 | info]) + n.to_bytes(size, 'big')
        raise ValueError('too big')
    if isinstance(v, bool):
        return bytes([0xf5 if v else 0xf4])
    if isinstance(v, int):
        return head(0, v) if v >= 0 else head(1, -1 - v)
    if isinstance(v, bytes):
        return head(2, len(v)) + v
    if isinstance(v, str):
        return head(3, len(v.encode())) + v.encode()
    if isinstance(v, list):
        return head(4, len(v)) + b''.join(map(cbor_encode, v))
    if isinstance(v, dict):
        return head(5, len(v)) + b''.join(cbor_encode(k) + cbor_encode(x) for k, x in v.items())
    raise ValueError(f'cannot encode {type(v).__name__}')


# --- P-256 ECDSA ----------------------------------------------------------------------------------------------------

P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
A = P - 3
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
     0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)


def on_curve(pt) -> bool:
    x, y = pt
    return 0 <= x < P and 0 <= y < P and (y * y - x * x * x - A * x - B) % P == 0


def _add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    (x1, y1), (x2, y2) = p1, p2
    if x1 == x2 and (y1 + y2) % P == 0:
        return None
    if p1 == p2:
        lam = (3 * x1 * x1 + A) * pow(2 * y1, -1, P) % P
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, P) % P
    x3 = (lam * lam - x1 - x2) % P
    return x3, (lam * (x1 - x3) - y1) % P


def mul(k: int, pt=G):
    out = None
    while k:
        if k & 1:
            out = _add(out, pt)
        pt = _add(pt, pt)
        k >>= 1
    return out


def der_signature(sig: bytes) -> tuple[int, int]:
    """(r, s) of an ASN.1 DER ECDSA signature."""
    if len(sig) < 8 or sig[0] != 0x30 or sig[1] != len(sig) - 2:
        raise ValueError('not a DER signature')
    out, i = [], 2
    for _ in range(2):
        if sig[i] != 2:
            raise ValueError('not a DER signature')
        n = sig[i + 1]
        out.append(int.from_bytes(sig[i + 2:i + 2 + n], 'big'))
        i += 2 + n
    return out[0], out[1]


def der_encode(r: int, s: int) -> bytes:
    def one(v: int) -> bytes:
        b = v.to_bytes((v.bit_length() + 8) // 8, 'big')
        return b'\x02' + bytes([len(b)]) + b
    body = one(r) + one(s)
    return b'\x30' + bytes([len(body)]) + body


def verify(pub: tuple[int, int], msg: bytes, sig: bytes) -> bool:
    try:
        r, s = der_signature(sig)
    except (ValueError, IndexError):
        return False
    if not (0 < r < N and 0 < s < N) or not on_curve(pub):
        return False
    e = int.from_bytes(hashlib.sha256(msg).digest(), 'big')
    w = pow(s, -1, N)
    pt = _add(mul(e * w % N), mul(r * w % N, pub))
    return pt is not None and pt[0] % N == r


# --- WebAuthn data ------------------------------------------------------------------------------------------------

def auth_data(raw: bytes, rp_id: str) -> dict:
    """The authenticator data's parts, its relying party and user-present flag checked."""
    if len(raw) < 37:
        raise Refused('The passkey answer is cut short')
    if not hmac.compare_digest(raw[:32], hashlib.sha256(rp_id.encode()).digest()):
        raise Refused(f'The passkey was made for another address than {rp_id}')
    flags = raw[32]
    if not flags & 1:
        raise Refused('The device did not confirm a person was there')
    out = {'flags': flags, 'count': int.from_bytes(raw[33:37], 'big')}
    if flags & 0x40:  # attested credential data
        n = int.from_bytes(raw[53:55], 'big')
        out['cred'] = raw[55:55 + n]
        key, _ = cbor_decode(raw, 55 + n)
        if not isinstance(key, dict) or key.get(1) != 2 or key.get(3) != -7 or key.get(-1) != 1:
            raise Refused('Only ES256 passkeys are taken')
        out['pub'] = (int.from_bytes(key[-2], 'big'), int.from_bytes(key[-3], 'big'))
        if not on_curve(out['pub']):
            raise Refused('The passkey\'s key is not valid')
    return out


def client_data(raw: bytes, kind: str, challenge: str, origin: str) -> None:
    try:
        cd = json.loads(raw)
    except ValueError:
        raise Refused('The passkey answer is not readable') from None
    if cd.get('type') != kind:
        raise Refused('The passkey answer is of the wrong kind')
    if not hmac.compare_digest(str(cd.get('challenge', '')), challenge):
        raise Refused('The passkey answer is for another request')
    if cd.get('origin') != origin:
        raise Refused(f'The passkey answer came from {cd.get("origin")}, not {origin}')


# --- the store ----------------------------------------------------------------------------------------------------

class Store:
    """Invites, devices and sessions in one JSON file. `now` is a clock (tests move it)."""

    def __init__(self, path: Path, now=time.time):
        self.path, self.now = Path(path), now

    def _read(self) -> dict:
        try:
            d = json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            d = {}
        d = d if isinstance(d, dict) else {}
        for k in ('invites', 'devices', 'sessions', 'challenges'):
            if not isinstance(d.get(k), dict):
                d[k] = {}
        t = self.now()
        for k in ('invites', 'sessions', 'challenges'):
            d[k] = {h: v for h, v in d[k].items() if isinstance(v, dict) and v.get('until', 0) > t}
        return d

    def _write(self, d: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(json.dumps(d, indent=1) + '\n')
        os.replace(tmp, self.path)

    # invites
    def invite(self, name: str, projects: list[str]) -> str:
        """A one-time invite's token, for a device called `name` that may see `projects` (their keys)."""
        name = re.sub(r'\s+', ' ', str(name)).strip()[:60] or 'Device'
        token = secrets.token_urlsafe(24)
        with _lock:
            d = self._read()
            d['invites'][_h(token)] = {'name': name, 'projects': sorted({str(p) for p in projects}),
                                       'until': self.now() + INVITE_TTL,
                                       'challenge': b64u(secrets.token_bytes(32))}
            self._write(d)
        return token

    def invite_options(self, token: str, rp_id: str, rp_name: str = 'Runner Home') -> dict:
        """navigator.credentials.create's options (binary fields base64url) for an open invite."""
        inv = self._read()['invites'].get(_h(token))
        if not inv:
            raise Refused('This invite link was used already or has expired: make a new one in Settings')
        return {'rp': {'id': rp_id, 'name': rp_name}, 'challenge': inv['challenge'],
                'user': {'id': b64u(_h(token)[:16].encode()), 'name': inv['name'], 'displayName': inv['name']},
                'pubKeyCredParams': [{'type': 'public-key', 'alg': -7}], 'timeout': 120000,
                'attestation': 'none',
                'authenticatorSelection': {'residentKey': 'required', 'userVerification': 'preferred'}}

    def register(self, token: str, client_json: bytes, attestation: bytes, origin: str, rp_id: str) -> tuple[str, str]:
        """Take an invite's passkey: (device id, session cookie value). The invite is spent, also when this fails
        after it was found, so a link that leaked once cannot be tried again."""
        with _lock:
            d = self._read()
            inv = d['invites'].pop(_h(token), None)
            self._write(d)
        if not inv:
            raise Refused('This invite link was used already or has expired: make a new one in Settings')
        client_data(client_json, 'webauthn.create', inv['challenge'], origin)
        try:
            att, _ = cbor_decode(attestation)
        except (ValueError, IndexError):
            raise Refused('The passkey answer is not readable') from None
        if not isinstance(att, dict) or not isinstance(att.get('authData'), bytes):
            raise Refused('The passkey answer is not readable')
        ad = auth_data(att['authData'], rp_id)
        if 'pub' not in ad:
            raise Refused('The device made no passkey')
        dev = secrets.token_hex(8)
        with _lock:
            d = self._read()
            d['devices'][dev] = {'name': inv['name'], 'projects': inv['projects'], 'cred': b64u(ad['cred']),
                                 'pub': [ad['pub'][0], ad['pub'][1]], 'count': ad['count'], 'added': self.now()}
            cookie = self._session(d, dev)
            self._write(d)
        return dev, cookie

    def _session(self, d: dict, dev: str) -> str:
        cookie = secrets.token_urlsafe(32)
        d['sessions'][_h(cookie)] = {'device': dev, 'until': self.now() + SESSION_TTL}
        return cookie

    # signing in again
    def sign_in_options(self, rp_id: str) -> dict:
        c = b64u(secrets.token_bytes(32))
        with _lock:
            d = self._read()
            d['challenges'][c] = {'until': self.now() + CHALLENGE_TTL}
            self._write(d)
        return {'challenge': c, 'rpId': rp_id, 'timeout': 120000, 'userVerification': 'preferred',
                'allowCredentials': []}

    def sign_in(self, cred_id: str, client_json: bytes, auth: bytes, sig: bytes, origin: str,
                rp_id: str) -> tuple[str, str]:
        """A passkey sign-in: (device id, session cookie value)."""
        try:
            challenge = str(json.loads(client_json).get('challenge', ''))
        except (ValueError, AttributeError):
            raise Refused('The passkey answer is not readable') from None
        with _lock:
            d = self._read()
            ok = d['challenges'].pop(challenge, None)
            self._write(d)
        if not ok:
            raise Refused('The sign-in request expired: try again')
        client_data(client_json, 'webauthn.get', challenge, origin)
        ad = auth_data(auth, rp_id)
        with _lock:
            d = self._read()
            dev = next((k for k, v in d['devices'].items() if v.get('cred') == cred_id), None)
            if dev is None:
                raise Refused('This device is not on this runner: ask for a new invite')
            v = d['devices'][dev]
            if not verify(tuple(v['pub']), auth + hashlib.sha256(client_json).digest(), sig):
                raise Refused('The passkey signature does not match')
            if ad['count'] and ad['count'] <= v.get('count', 0):
                raise Refused('The passkey was used from a copy: remove this device and invite it again')
            v['count'] = ad['count']
            cookie = self._session(d, dev)
            self._write(d)
        return dev, cookie

    # sessions and devices
    def device(self, cookie: str) -> dict | None:
        """The signed-in device of a session cookie, {'id', 'name', 'projects'}; None for none."""
        if not cookie:
            return None
        d = self._read()
        s = d['sessions'].get(_h(cookie))
        v = s and d['devices'].get(s.get('device'))
        return {'id': s['device'], 'name': v['name'], 'projects': list(v['projects'])} if v else None

    def devices(self) -> list[dict]:
        return [{'id': k, 'name': v['name'], 'projects': v['projects'], 'added': v.get('added')}
                for k, v in sorted(self._read()['devices'].items(), key=lambda kv: kv[1].get('added') or 0)]

    def remove(self, dev: str) -> bool:
        with _lock:
            d = self._read()
            if d['devices'].pop(dev, None) is None:
                return False
            d['sessions'] = {h: s for h, s in d['sessions'].items() if s.get('device') != dev}
            self._write(d)
        return True


def sees(device: dict | None, project: str) -> bool:
    return bool(device) and project in device['projects']


def cookie_of(header: str | None) -> str:
    for part in (header or '').split(';'):
        k, _, v = part.strip().partition('=')
        if k == COOKIE:
            return v
    return ''


def set_cookie(value: str, https: bool) -> str:
    return (f'{COOKIE}={value}; Path=/; Max-Age={SESSION_TTL}; HttpOnly; SameSite=Strict'
            + ('; Secure' if https else ''))


def device_may(method: str, path: str) -> bool:
    """The paths a signed-in device may use beside its projects' /p/KEY/: Home's page and its project list."""
    return (method == 'GET' and path in ('/', '/index.html', '/projects')) or path.startswith('/p/')


# --- the pages ----------------------------------------------------------------------------------------------------

_JS = r"""
const b=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));
const u=a=>btoa(String.fromCharCode(...new Uint8Array(a))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const say=t=>document.getElementById('say').textContent=t;
async function post(p,o){const r=await fetch(p,{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify(o),credentials:'same-origin'});return r.json();}
async function go(){
 try{
  if(!window.PublicKeyCredential){say('This browser cannot make passkeys here: open the link over https.');return;}
  if(TOKEN){
   const o=await post('/passkey/options',{invite:TOKEN}); if(!o.ok){say(o.out);return;}
   const p=o.options; p.challenge=b(p.challenge); p.user.id=b(p.user.id);
   const c=await navigator.credentials.create({publicKey:p});
   const r=await post('/passkey/register',{invite:TOKEN,client:u(c.response.clientDataJSON),
     attestation:u(c.response.attestationObject)});
   if(!r.ok){say(r.out);return;}
  }else{
   const o=await post('/passkey/options',{}); if(!o.ok){say(o.out);return;}
   const p=o.options; p.challenge=b(p.challenge);
   const c=await navigator.credentials.get({publicKey:p});
   const r=await post('/passkey/sign-in',{id:c.id,client:u(c.response.clientDataJSON),
     auth:u(c.response.authenticatorData),sig:u(c.response.signature)});
   if(!r.ok){say(r.out);return;}
  }
  location.replace('/');
 }catch(e){say('No passkey was made or used: '+e.message);}
}
"""


def page(invite: str = '') -> str:
    what = ('Make a passkey for this device to open this runner.' if invite
            else 'Sign in to this runner with this device\'s passkey.')
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<title>Runner Home: passkey</title><style>body{font:16px system-ui;margin:2em;max-width:30em}'
            'button{font:inherit;padding:.6em 1.2em}</style></head><body>'
            f'<h1>{"Device invite" if invite else "Sign in"}</h1><p>{what}</p>'
            f'<button onclick="go()">{"Make a passkey" if invite else "Sign in with a passkey"}</button>'
            f'<p id="say"></p><script>const TOKEN={json.dumps(invite)};{_JS}</script></body></html>')
