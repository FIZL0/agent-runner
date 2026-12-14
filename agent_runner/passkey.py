"""F528: sign in to the run page with a passkey (Face ID, fingerprint) instead of the token in the link.

A device signed in with the token registers a passkey (GET then POST /passkey/register); later, the sign-in page
(/ with no token) asks for it (GET then POST /passkey/signin) and, when the server's WebAuthn checks pass, hands the
page its token. Only ES256 (P-256) keys and "none" attestation: what Safari, Chrome and Android give. Passkeys need
https, so this works on the Tailscale address only. Kept in <notes>/passkeys.json; the token link keeps working.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time
from pathlib import Path

from agent_runner import web_push as P

PASSKEYS_ON = False  # F729a: passkeys are off; the token address signs in. The code stays for later.
FILE = 'passkeys.json'
TTL = 300.0  # a challenge's life, seconds


class Bad(ValueError):
    pass


# --- CBOR, the part WebAuthn uses ---------------------------------------------------------------------------------
def cbor(data: bytes, i: int = 0):
    """(value, next index) of the CBOR item at data[i]."""
    if i >= len(data):
        raise Bad('short CBOR')
    head = data[i]
    major, info = head >> 5, head & 31
    i += 1
    if info < 24:
        n = info
    elif info in (24, 25, 26, 27):
        size = 1 << (info - 24)
        if i + size > len(data):
            raise Bad('short CBOR')
        n, i = int.from_bytes(data[i:i + size], 'big'), i + size
    else:
        raise Bad('CBOR without a length')
    if major == 0:
        return n, i
    if major == 1:
        return -1 - n, i
    if major in (2, 3):
        if i + n > len(data):
            raise Bad('short CBOR')
        raw = data[i:i + n]
        return (raw if major == 2 else raw.decode()), i + n
    if major == 4:
        out = []
        for _ in range(n):
            v, i = cbor(data, i)
            out.append(v)
        return out, i
    if major == 5:
        m = {}
        for _ in range(n):
            k, i = cbor(data, i)
            v, i = cbor(data, i)
            m[k] = v
        return m, i
    if major == 7:
        return {20: False, 21: True, 22: None}.get(info), i
    raise Bad('CBOR tag')


def der_sig(sig: bytes) -> bytes:
    """A DER ECDSA signature as r || s, 64 bytes."""
    try:
        if sig[0] != 0x30:
            raise Bad('not DER')
        i, out = 2, b''
        for _ in range(2):
            if sig[i] != 0x02:
                raise Bad('not DER')
            n = sig[i + 1]
            out += int.from_bytes(sig[i + 2:i + 2 + n], 'big').to_bytes(32, 'big')
            i += 2 + n
        return out
    except (IndexError, OverflowError) as e:
        raise Bad('bad signature') from e


def auth_data(raw: bytes, rp_id: str) -> dict:
    """The authenticator data's parts, after its rp id and user-present checks."""
    if len(raw) < 37:
        raise Bad('short authenticator data')
    if raw[:32] != hashlib.sha256(rp_id.encode()).digest():
        raise Bad('passkey of another site')
    flags = raw[32]
    if not flags & 1:
        raise Bad('no user presence')
    out = {'flags': flags, 'count': int.from_bytes(raw[33:37], 'big')}
    if flags & 0x40:  # attested credential data
        if len(raw) < 55:
            raise Bad('short authenticator data')
        n = int.from_bytes(raw[53:55], 'big')
        if not n or len(raw) < 55 + n:
            raise Bad('short authenticator data')
        out['id'] = raw[55:55 + n]
        out['key'], _ = cbor(raw, 55 + n)
    return out


def cose_point(key) -> bytes:
    """The raw P-256 point of a COSE ES256 key."""
    if not isinstance(key, dict) or key.get(1) != 2 or key.get(3) != -7 or key.get(-1) != 1:
        raise Bad('only ES256 passkeys')
    x, y = key.get(-2), key.get(-3)
    if not (isinstance(x, bytes) and isinstance(y, bytes) and len(x) == len(y) == 32):
        raise Bad('bad key')
    pt = b'\x04' + x + y
    P.point_of(pt)
    return pt


class Passkeys:
    """One run's registered passkeys and its open challenges."""

    def __init__(self, path: Path):
        self.path, self.lock, self.open = path, threading.Lock(), {}
        try:
            self.data = json.loads(path.read_text())
            assert isinstance(self.data.get('keys'), list)
        except (OSError, ValueError, AssertionError, AttributeError):
            self.data = {'keys': []}

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data, indent=1))
        try:
            tmp.chmod(0o600)
        except OSError:
            pass
        tmp.replace(self.path)

    def _challenge(self, kind: str) -> str:
        c = P.b64u(secrets.token_bytes(32))
        now = time.time()
        with self.lock:
            self.open = {k: v for k, v in self.open.items() if v[1] > now}
            if len(self.open) >= 256:  # a flood of sign-in asks: the oldest goes
                self.open.pop(min(self.open, key=lambda k: self.open[k][1]))
            self.open[c] = (kind, now + TTL)
        return c

    def _client(self, raw: bytes, kind: str, rp_id: str) -> None:
        try:
            cd = json.loads(raw)
        except ValueError as e:
            raise Bad('bad client data') from e
        if cd.get('type') != f'webauthn.{kind}':
            raise Bad('wrong kind of request')
        with self.lock:
            got = self.open.pop(str(cd.get('challenge')), None)
        if not got or got[0] != kind or got[1] < time.time():
            raise Bad('unknown or old challenge')
        origin = str(cd.get('origin', ''))
        if origin != f'https://{rp_id}' and not origin.startswith(f'https://{rp_id}:'):
            raise Bad('passkeys work over https at this address only')

    def register_options(self, rp_id: str, name: str) -> dict:
        return {'challenge': self._challenge('create'), 'rp': {'id': rp_id, 'name': name},
                'user': {'id': P.b64u(hashlib.sha256(name.encode()).digest()[:16]), 'name': name, 'displayName': name},
                'pubKeyCredParams': [{'type': 'public-key', 'alg': -7}], 'attestation': 'none',
                'authenticatorSelection': {'residentKey': 'required', 'userVerification': 'required'},
                'excludeCredentials': [{'type': 'public-key', 'id': k['id']} for k in self.data['keys']]}

    def register(self, rp_id: str, body: dict, label: str = '') -> dict:
        try:
            self._client(P.unb64u(body['clientDataJSON']), 'create', rp_id)
            att, _ = cbor(P.unb64u(body['attestationObject']))
            if not isinstance(att, dict) or not isinstance(att.get('authData'), bytes):
                raise Bad('bad attestation')
            ad = auth_data(att['authData'], rp_id)
            if 'id' not in ad:
                raise Bad('no passkey in the answer')
            pt = cose_point(ad['key'])
        except (Bad, KeyError, TypeError, ValueError) as e:
            return {'ok': False, 'out': f'The passkey was not kept: {e}'}
        with self.lock:
            cid = P.b64u(ad['id'])
            self.data['keys'] = [k for k in self.data['keys'] if k['id'] != cid] + [
                {'id': cid, 'public': P.b64u(pt), 'count': ad['count'], 'rp': rp_id, 'label': label[:80],
                 'added': int(time.time())}]
            self._save()
        return {'ok': True, 'out': 'Passkey kept: sign in with it from the sign-in page.'}

    def signin_options(self, rp_id: str) -> dict:
        return {'challenge': self._challenge('get'), 'rpId': rp_id, 'userVerification': 'required',
                'allowCredentials': [{'type': 'public-key', 'id': k['id']} for k in self.data['keys']
                                     if k.get('rp') == rp_id]}

    def signin(self, rp_id: str, body: dict) -> bool:
        """True when the answer is signed by a kept passkey of this address."""
        try:
            key = next((k for k in self.data['keys'] if k['id'] == body['id'] and k.get('rp') == rp_id), None)
            if key is None:
                raise Bad('unknown passkey')
            cdata, adata = P.unb64u(body['clientDataJSON']), P.unb64u(body['authenticatorData'])
            self._client(cdata, 'get', rp_id)
            ad = auth_data(adata, rp_id)
            if not ad['flags'] & 4:
                raise Bad('no user verification')
            msg = adata + hashlib.sha256(cdata).digest()
            if not P.verify(P.unb64u(key['public']), msg, der_sig(P.unb64u(body['signature']))):
                raise Bad('bad signature')
            if ad['count'] and ad['count'] <= key.get('count', 0):
                raise Bad('a copied passkey')
        except (Bad, KeyError, TypeError, ValueError):
            return False
        with self.lock:
            key['count'] = ad['count']
            self._save()
        return True


SIGNIN_HTML = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sign in</title><style>body{font:16px system-ui,sans-serif;max-width:28em;margin:3em auto;padding:0 1em;color-scheme:light dark}
button{font:inherit;padding:.7em 1.2em;border-radius:.6em;border:0;background:#2b6de8;color:#fff}#out{margin-top:1em}</style></head>
<body><h1>Sign in to the run page</h1><p>Sign in with a passkey (Face ID or fingerprint) kept on this device, or open the
address <code>status</code> prints.</p><button id="go">Sign in with a passkey</button><p id="out"></p><script>
const b=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')+'='.repeat((4-s.length%4)%4)),c=>c.charCodeAt(0));
const u=a=>btoa(String.fromCharCode(...new Uint8Array(a))).replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,'');
const out=document.getElementById('out');
document.getElementById('go').onclick=async()=>{try{
 if(!window.PublicKeyCredential)throw new Error('Passkeys work over https only: open the Tailscale address.');
 const o=await(await fetch('/passkey/signin')).json();
 const c=await navigator.credentials.get({publicKey:{...o,challenge:b(o.challenge),allowCredentials:o.allowCredentials.map(x=>({...x,id:b(x.id)}))}});
 const r=c.response,j=await(await fetch('/passkey/signin',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:u(c.rawId),
  clientDataJSON:u(r.clientDataJSON),authenticatorData:u(r.authenticatorData),signature:u(r.signature)})})).json();
 if(!j.ok)throw new Error(j.out);location.replace(j.url);
}catch(e){out.textContent=String(e.message||e)}};
</script></body></html>"""
