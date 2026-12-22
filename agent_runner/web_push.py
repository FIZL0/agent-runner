"""F524: Web Push for the run app on a Home Screen: a push when an item lands under Needs you (a task that blocks
is one) or a task finishes, with its plain line, opening that item on a tap; none while the page is visible.

    GET  /sw.js?t=TOKEN           the service worker (shows a push, opens its item on a tap)
    GET  /push/key?t=TOKEN        {"ok", "key"}: the VAPID public key, for the page's subscribe
    POST /push/subscribe?t=TOKEN  {"subscription": PushSubscription JSON}: kept for this run
    POST /push/seen?t=TOKEN       {"visible": bool}: the page says it is in view (sent again every SEEN_EVERY s)

The VAPID key pair is made once and kept with the subscriptions in <notes>/web-push.json (never sent to the page
but its public half). Standard library only: P-256 (ECDH, ES256), HKDF and AES-128-GCM are written out here, for
RFC 8291's aes128gcm and RFC 8292's VAPID. iOS 16.4+ only lets an app installed from the Home Screen subscribe,
and only after a tap, so Settings has the button.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import struct
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

FILE = 'web-push.json'
VISIBLE_FOR = 75.0  # s a "visible" word from the page holds; the page sends it again every 30 s
TTL = 24 * 3600
SUB = 'mailto:agent-runner@users.noreply.github.com'
GONE = (404, 410)


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode()


def unb64u(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


# --- P-256 -------------------------------------------------------------------------------------------------------
P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
     0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)


def _add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    (x1, y1), (x2, y2) = p1, p2
    if x1 == x2:
        if (y1 + y2) % P == 0:
            return None
        lam = (3 * x1 * x1 - 3) * pow(2 * y1, -1, P) % P
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, P) % P
    x3 = (lam * lam - x1 - x2) % P
    return x3, (lam * (x1 - x3) - y1) % P


def mul(k: int, pt=G):
    r = None
    while k:
        if k & 1:
            r = _add(r, pt)
        pt, k = _add(pt, pt), k >> 1
    return r


def point_bytes(pt) -> bytes:
    return b'\x04' + pt[0].to_bytes(32, 'big') + pt[1].to_bytes(32, 'big')


def point_of(raw: bytes):
    if len(raw) != 65 or raw[0] != 4:
        raise ValueError('not an uncompressed P-256 point')
    x, y = int.from_bytes(raw[1:33], 'big'), int.from_bytes(raw[33:], 'big')
    if (y * y - (x ** 3 - 3 * x + B)) % P:
        raise ValueError('not on P-256')
    return x, y


def new_key() -> tuple[int, bytes]:
    d = secrets.randbelow(N - 1) + 1
    return d, point_bytes(mul(d))


def sign(d: int, msg: bytes) -> bytes:
    """ES256: r || s, 64 bytes."""
    z = int.from_bytes(hashlib.sha256(msg).digest(), 'big')
    while True:
        k = secrets.randbelow(N - 1) + 1
        r = mul(k)[0] % N
        s = pow(k, -1, N) * (z + r * d) % N
        if r and s:
            return r.to_bytes(32, 'big') + s.to_bytes(32, 'big')


def verify(pub: bytes, msg: bytes, sig: bytes) -> bool:
    q, r, s = point_of(pub), int.from_bytes(sig[:32], 'big'), int.from_bytes(sig[32:], 'big')
    if not (0 < r < N and 0 < s < N):
        return False
    z, w = int.from_bytes(hashlib.sha256(msg).digest(), 'big'), pow(s, -1, N)
    pt = _add(mul(z * w % N), mul(r * w % N, q))
    return pt is not None and pt[0] % N == r


# --- AES-128-GCM -------------------------------------------------------------------------------------------------
def _sbox() -> list[int]:
    def gmul(a, b):
        r = 0
        while b:
            if b & 1:
                r ^= a
            a = ((a << 1) ^ 0x11b) if a & 0x80 else a << 1
            b >>= 1
        return r
    box = []
    for x in range(256):
        inv = next((y for y in range(1, 256) if gmul(x, y) == 1), 0) if x else 0
        s = inv
        for i in range(1, 5):
            s ^= ((inv << i) | (inv >> (8 - i))) & 0xff
        box.append(s ^ 0x63)
    return box


SBOX = _sbox()


def _xt(a: int) -> int:
    return ((a << 1) ^ 0x1b) & 0xff if a & 0x80 else a << 1


def _expand(key: bytes) -> list[list[int]]:
    w = [list(key[i:i + 4]) for i in range(0, 16, 4)]
    rc = 1
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = [SBOX[b] for b in t[1:] + t[:1]]
            t[0] ^= rc
            rc = _xt(rc)
        w.append([a ^ b for a, b in zip(w[i - 4], t)])
    return [sum(w[r * 4:r * 4 + 4], []) for r in range(11)]


def aes_block(rk: list[list[int]], block: bytes) -> bytes:
    s = [b ^ k for b, k in zip(block, rk[0])]
    for rnd in range(1, 11):
        s = [SBOX[b] for b in s]
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]  # shift rows (column-major state)
        if rnd < 10:
            m = []
            for c in range(4):
                a = s[c * 4:c * 4 + 4]
                t = a[0] ^ a[1] ^ a[2] ^ a[3]
                m += [a[i] ^ t ^ _xt(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
            s = m
        s = [b ^ k for b, k in zip(s, rk[rnd])]
    return bytes(s)


def _ghash(h: int, data: bytes) -> int:
    y = 0
    for i in range(0, len(data), 16):
        y ^= int.from_bytes(data[i:i + 16].ljust(16, b'\0'), 'big')
        z, v = 0, h
        for bit in range(127, -1, -1):
            if (y >> bit) & 1:
                z ^= v
            v = (v >> 1) ^ (0xe1 << 120) if v & 1 else v >> 1
        y = z
    return y


def _gcm(key: bytes, iv: bytes, data: bytes) -> tuple[bytes, Callable[[bytes], bytes]]:
    rk = _expand(key)
    h = int.from_bytes(aes_block(rk, bytes(16)), 'big')
    out = bytearray()
    for i in range(0, len(data), 16):
        ks = aes_block(rk, iv + struct.pack('>I', i // 16 + 2))
        out += bytes(a ^ b for a, b in zip(data[i:i + 16], ks))

    def tag(ct: bytes) -> bytes:
        pad = ct + bytes(-len(ct) % 16) + struct.pack('>QQ', 0, len(ct) * 8)
        return (_ghash(h, pad) ^ int.from_bytes(aes_block(rk, iv + b'\0\0\0\1'), 'big')).to_bytes(16, 'big')
    return bytes(out), tag


def gcm_encrypt(key: bytes, iv: bytes, plain: bytes) -> bytes:
    ct, tag = _gcm(key, iv, plain)
    return ct + tag(ct)


def gcm_decrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    ct, want = data[:-16], data[-16:]
    plain, tag = _gcm(key, iv, ct)
    if not hmac.compare_digest(tag(ct), want):
        raise ValueError('bad tag')
    return plain


# --- RFC 8291 and 8292 -------------------------------------------------------------------------------------------
def _hmac(key: bytes, data: bytes) -> bytes:
    return hmac.new(key, data, hashlib.sha256).digest()


def encrypt(ua_pub: bytes, auth: bytes, plain: bytes, as_key: tuple[int, bytes] | None = None,
            salt: bytes | None = None) -> bytes:
    """The aes128gcm body of one push to the subscription with public key `ua_pub` and secret `auth`."""
    d, as_pub = as_key or new_key()
    salt = salt or secrets.token_bytes(16)
    shared = mul(d, point_of(ua_pub))[0].to_bytes(32, 'big')
    ikm = _hmac(_hmac(auth, shared), b'WebPush: info\0' + ua_pub + as_pub + b'\1')
    prk = _hmac(salt, ikm)
    cek = _hmac(prk, b'Content-Encoding: aes128gcm\0\1')[:16]
    nonce = _hmac(prk, b'Content-Encoding: nonce\0\1')[:12]
    return salt + struct.pack('>IB', 4096, 65) + as_pub + gcm_encrypt(cek, nonce, plain + b'\2')


def vapid(endpoint: str, d: int, pub: bytes, now: float | None = None) -> str:
    """The Authorization header's value for a push to `endpoint`."""
    u = urlsplit(endpoint)
    claims = {'aud': f'{u.scheme}://{u.netloc}', 'exp': int((now or time.time()) + 12 * 3600), 'sub': SUB}
    head = b64u(b'{"typ":"JWT","alg":"ES256"}') + '.' + b64u(json.dumps(claims, separators=(',', ':')).encode())
    return f'vapid t={head}.{b64u(sign(d, head.encode()))}, k={b64u(pub)}'


def post(endpoint: str, headers: dict, body: bytes) -> int:
    """Send one push; its HTTP status (0: not reached)."""
    req = urllib.request.Request(endpoint, data=body, headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (OSError, ValueError):
        return 0


# --- what is pushed ----------------------------------------------------------------------------------------------
def items(snap: dict) -> dict[str, str]:
    """What a push is for, now: {page hash: its plain line}: each Needs you item (a stuck task says so), nothing
    else (F564)."""
    got: dict[str, str] = {}
    for n in snap.get('needs') or []:
        if n.get('id'):
            line = str(n.get('ask') or n.get('label') or n['id'])
            got[f'need-{n["id"]}'] = f'Stuck: {n["id"]} {n.get("title") or ""}'.strip() + f': {line}' \
                if n.get('label') in ('BLOCKED', 'STUCK') else line
    # F564: only Needs you items push; a task that finished or a release out never does (`run notify` is the way to
    # say one on purpose)
    return got


class Pusher:
    """The keys, the subscriptions, and what was pushed for, of one run."""

    def __init__(self, path: Path, sender: Callable[[str, dict, bytes], int] = post, title: str = 'agent-runner'):
        self.path, self.sender, self.title = path, sender, title
        self.lock, self.seen_at, self.known = threading.Lock(), 0.0, None
        self.data = self._load()

    def _load(self) -> dict:
        try:
            d = json.loads(self.path.read_text())
            if isinstance(d, dict) and d.get('private'):
                d.setdefault('subs', [])
                return d
        except (OSError, ValueError):
            pass
        k, pub = new_key()
        d = {'private': f'{k:064x}', 'public': b64u(pub), 'subs': []}
        self._save(d)
        return d

    def _save(self, d: dict | None = None) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(d or self.data, indent=1))
        try:
            tmp.chmod(0o600)
        except OSError:
            pass
        tmp.replace(self.path)

    def public(self) -> str:
        return self.data['public']

    def subscribe(self, sub: dict) -> dict:
        try:
            ep, keys = str(sub['endpoint']), sub['keys']
            point_of(unb64u(keys['p256dh']))
            if not ep.startswith('https://') or len(unb64u(keys['auth'])) < 16:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return {'ok': False, 'out': 'That is not a push subscription.'}
        with self.lock:
            self.data['subs'] = [s for s in self.data['subs'] if s['endpoint'] != ep]
            self.data['subs'].append({'endpoint': ep, 'p256dh': keys['p256dh'], 'auth': keys['auth']})
            self._save()
        return {'ok': True, 'out': 'Notifications are on for this device.'}

    def seen(self, visible: bool) -> None:
        self.seen_at = time.monotonic() if visible else 0.0

    def visible(self) -> bool:
        return bool(self.seen_at) and time.monotonic() - self.seen_at < VISIBLE_FOR

    def send(self, payload: dict) -> int:
        """Push `payload` to every subscription; a gone one is dropped. How many took it."""
        body, sent, gone = json.dumps(payload, ensure_ascii=False).encode(), 0, []
        d = int(self.data['private'], 16)
        pub = unb64u(self.data['public'])
        for s in list(self.data['subs']):
            try:
                enc = encrypt(unb64u(s['p256dh']), unb64u(s['auth']), body)
            except (ValueError, KeyError):
                gone.append(s['endpoint'])
                continue
            code = self.sender(s['endpoint'], {'Authorization': vapid(s['endpoint'], d, pub), 'TTL': str(TTL),
                                               'Content-Encoding': 'aes128gcm', 'Urgency': 'high',
                                               'Content-Type': 'application/octet-stream'}, enc)
            if code in GONE:
                gone.append(s['endpoint'])
            elif 200 <= code < 300:
                sent += 1
        if gone:
            with self.lock:
                self.data['subs'] = [s for s in self.data['subs'] if s['endpoint'] not in gone]
                self._save()
        return sent

    def notice(self, snap: dict) -> int:
        """A new look at the run: a push for each thing that is new since the last look (none the first time, and
        none while the page is visible). How many pushes went."""
        now = items(snap)
        from agent_runner.need_device_card import device_hashes
        devs = device_hashes(snap)  # F836: one push per missing device, not one per task or lead change
        was, self.known = self.known, set(now)
        had, self.known_devices = getattr(self, 'known_devices', set()), set(devs.values())
        if was is None or not self.data['subs'] or self.visible():
            return 0
        return sum(1 for h in now if h not in was and (h not in devs or devs[h] not in had) and self.send({'title': self.title, 'body': now[h], 'hash': h, 'need': h[5:]}))


def notice_projects(pusher: Pusher, snaps: dict[str, dict]) -> int:
    """Runner Home's look at every project: {project key: its run's snapshot}. A push for each thing new in a project
    since its last look (none on a project's first look, none while Home's page is visible), opening the item in that
    project's run app (p/KEY/). How many pushes went."""
    known = pusher.__dict__.setdefault('known_by', {})
    quiet = not pusher.data['subs'] or pusher.visible()
    sent = 0
    for key, snap in snaps.items():
        now, was = items(snap), known.get(key)
        known[key] = set(now)
        if was is None or quiet:
            continue
        name = str(snap.get('project') or key)
        sent += sum(1 for h in now if h not in was and pusher.send(
            {'title': name, 'body': now[h], 'hash': h, 'need': h[5:], 'project': key, 'url': f'p/{key}/'}))
    return sent


def watch_home(pusher: Pusher, looks: Callable[[], dict], stopped: threading.Event, every: float = 15.0) -> None:
    """The loop beside Runner Home: look at every project whose run is up while there is a subscription."""
    while not stopped.wait(every):
        if not pusher.data['subs']:
            pusher.__dict__['known_by'] = {}
            continue
        try:
            notice_projects(pusher, looks())
        except Exception:  # noqa: BLE001 - a bad look or send tries again next time
            pass


def watch(pusher: Pusher, snap: Callable[[], str], stopped: threading.Event, every: float = 5.0) -> None:
    """The loop beside a run's page: look at the snapshot while there is a subscription."""
    while not stopped.wait(every):
        if not pusher.data['subs']:
            pusher.known = None
            continue
        try:
            look = json.loads(snap())
            pusher.notice(look)
            from agent_runner import digest
            digest.tick(pusher.send, look)  # F655: the daily Needs you digest, once a day
        except Exception:  # noqa: BLE001 - a bad look or send tries again next time
            pass


SW_JS = r"""/* F524: the run app's service worker: a push shows its line; a tap opens its item */
self.addEventListener('push',e=>{
  let d={};try{d=e.data.json()}catch(x){d={body:e.data?e.data.text():''}}
  e.waitUntil(self.registration.showNotification(d.title||'agent-runner',{body:d.body||'',tag:(d.url||'')+(d.hash||''),data:{hash:d.hash||'',url:d.url||''}}));
});
self.addEventListener('notificationclick',e=>{
  e.notification.close();
  const nd=e.notification.data||{};  /* url: Runner Home's push names the project's app (p/KEY/) */
  const url=self.registration.scope+(nd.url||'')+self.location.search+(nd.hash?'#'+nd.hash:'');
  e.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(cs=>{
    for(const c of cs)if(c.url.startsWith(self.registration.scope)&&'navigate'in c)return c.navigate(url).then(w=>(w||c).focus());
    return clients.openWindow(url);
  }));
});
/* F527: a fetch handler, so the app is installable; it leaves every request to the network */
self.addEventListener('fetch',()=>{});
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(clients.claim()));
"""


def notify(line: str, paths: list[Path], sender: Callable[[str, dict, bytes], int] = post,
           title: str = 'agent-runner') -> tuple[int, str]:
    """F540 `run notify "<line>"`: push one line to every home screen app subscribed in `paths` (the run's, Runner
    Home's); a tap opens the run page. (how many took it, the plain answer)."""
    subs = [p for p in paths if p.exists()]
    pushers = [Pusher(p, sender, title) for p in subs]
    pushers = [x for x in pushers if x.data['subs']]
    if not pushers:
        return 0, 'Cannot notify: no device has notifications on (Settings > Notifications on the run page).'
    sent = sum(x.send({'title': title, 'body': line, 'hash': ''}) for x in pushers)
    return sent, f'Sent to {sent} device{"" if sent == 1 else "s"}.' if sent else 'Cannot notify: no device took the push.'


def cmd_notify(argv: list[str], sender: Callable[[str, dict, bytes], int] | None = None) -> int:
    """F540 `agent-runner notify "<line>"`: a web push of one line to the person's home screen app, from any agent;
    exit 1 with a plain line when no device has notifications on."""
    import argparse
    from agent_runner import state as S
    from agent_runner.home import config_dir
    a = argparse.ArgumentParser(prog='agent-runner notify', description='Push one line to the home screen app.')
    a.add_argument('line')
    line = a.parse_args(argv).line
    S.init()
    try:
        title = S.project() or 'agent-runner'
    except Exception:  # noqa: BLE001 - no project name
        title = 'agent-runner'
    sent, said = notify(line, [S.C.notes(FILE), config_dir() / f'home-{FILE}'], sender or post, title)
    print(said)
    return 0 if sent else 1
