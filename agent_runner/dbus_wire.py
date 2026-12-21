"""F821: a small D-Bus session bus client, standard library only: enough to put a StatusNotifierItem (a tray icon)
and its com.canonical.dbusmenu menu on the bus. It marshals by signature (y b i u s o g v a ( { ), answers method calls
through a handler, and emits signals. Little-endian messages; EXTERNAL authentication over a unix socket."""
from __future__ import annotations

import os
import socket
import struct

ALIGN = {'y': 1, 'b': 4, 'n': 2, 'q': 2, 'i': 4, 'u': 4, 'x': 8, 't': 8, 'd': 8, 's': 4, 'o': 4, 'g': 1,
         'a': 4, '(': 8, '{': 8, 'v': 1, 'h': 4}
FIXED = {'y': '<B', 'b': '<I', 'n': '<h', 'q': '<H', 'i': '<i', 'u': '<I', 'x': '<q', 't': '<Q', 'd': '<d', 'h': '<I'}
CALL, RETURN, ERROR, SIGNAL = 1, 2, 3, 4


def split(sig: str) -> list[str]:
    """The complete types of a signature: 'sa{sv}(ii)' -> ['s', 'a{sv}', '(ii)']."""
    out, i = [], 0
    while i < len(sig):
        j = _end(sig, i)
        out.append(sig[i:j])
        i = j
    return out


def _end(sig: str, i: int) -> int:
    c = sig[i]
    if c == 'a':
        return _end(sig, i + 1)
    if c in '({':
        close, depth, j = {'(': ')', '{': '}'}[c], 0, i
        while True:
            if sig[j] in '({':
                depth += 1
            elif sig[j] in ')}':
                depth -= 1
                if depth == 0:
                    return j + 1
            j += 1
    return i + 1


class Writer:
    def __init__(self, start: int = 0):
        self.buf, self.start = bytearray(), start

    def pad(self, n: int) -> None:
        self.buf += b'\0' * ((-(self.start + len(self.buf))) % n)

    def put(self, sig: str, v) -> None:
        for t, x in zip(split(sig), v):
            self.one(t, x)

    def one(self, t: str, v) -> None:
        c = t[0]
        self.pad(ALIGN[c])
        if c in FIXED:
            self.buf += struct.pack(FIXED[c], int(bool(v)) if c == 'b' else v)
        elif c in 'so':
            b = str(v).encode('utf-8')
            self.buf += struct.pack('<I', len(b)) + b + b'\0'
        elif c == 'g':
            b = str(v).encode('ascii')
            self.buf += bytes([len(b)]) + b + b'\0'
        elif c == 'v':
            vs, vv = v
            self.one('g', vs)
            self.one(vs, vv)
        elif c == '(':
            self.put(t[1:-1], v)
        elif c == 'a':
            el = t[1:]
            at = len(self.buf)
            self.buf += b'\0\0\0\0'
            self.pad(ALIGN[el[0]])
            first = len(self.buf)
            if el[0] == '{':
                kt, vt = split(el[1:-1])
                for k, x in (v.items() if isinstance(v, dict) else v):
                    self.pad(8)
                    self.one(kt, k)
                    self.one(vt, x)
            elif el == 'y' and isinstance(v, (bytes, bytearray)):
                self.buf += v
            else:
                for x in v:
                    self.one(el, x)
            struct.pack_into('<I', self.buf, at, len(self.buf) - first)
        else:
            raise ValueError(f'type {t} not supported')


class Reader:
    def __init__(self, data: bytes, pos: int = 0):
        self.d, self.p = data, pos

    def pad(self, n: int) -> None:
        self.p += (-self.p) % n

    def get(self, sig: str) -> list:
        return [self.one(t) for t in split(sig)]

    def one(self, t: str):
        c = t[0]
        self.pad(ALIGN[c])
        if c in FIXED:
            f = FIXED[c]
            v = struct.unpack_from(f, self.d, self.p)[0]
            self.p += struct.calcsize(f)
            return bool(v) if c == 'b' else v
        if c in 'so':
            n = struct.unpack_from('<I', self.d, self.p)[0]
            v = self.d[self.p + 4:self.p + 4 + n].decode('utf-8', 'replace')
            self.p += 5 + n
            return v
        if c == 'g':
            n = self.d[self.p]
            v = self.d[self.p + 1:self.p + 1 + n].decode('ascii')
            self.p += 2 + n
            return v
        if c == 'v':
            vs = self.one('g')
            return (vs, self.one(vs))
        if c == '(':
            return tuple(self.get(t[1:-1]))
        if c == 'a':
            n = self.one('u')
            el = t[1:]
            self.pad(ALIGN[el[0]])
            end = self.p + n
            if el == 'y':
                v = bytes(self.d[self.p:end])
                self.p = end
                return v
            if el[0] == '{':
                kt, vt = split(el[1:-1])
                out = {}
                while self.p < end:
                    self.pad(8)
                    k = self.one(kt)
                    out[k] = self.one(vt)
                return out
            out = []
            while self.p < end:
                out.append(self.one(el))
            return out
        raise ValueError(f'type {t} not supported')


FIELDS = {1: 'path', 2: 'interface', 3: 'member', 4: 'error', 5: 'reply', 6: 'dest', 7: 'sender', 8: 'sig'}
FIELD_TYPE = {1: 'o', 2: 's', 3: 's', 4: 's', 5: 'u', 6: 's', 7: 's', 8: 'g'}


def message(kind: int, serial: int, fields: dict, sig: str = '', body: tuple = ()) -> bytes:
    """One whole message: `fields` by name (path, interface, member, error, reply, dest), the body by `sig`."""
    w = Writer()
    w.put(sig, body) if sig else None
    code = {v: k for k, v in FIELDS.items()}
    fl = [(code[k], (FIELD_TYPE[code[k]], v)) for k, v in fields.items() if v is not None]
    if sig:
        fl.append((8, ('g', sig)))
    h = Writer()
    h.put('yyyyuua(yv)', (ord('l'), kind, 0, 1, len(w.buf), serial, fl))
    h.pad(8)
    return bytes(h.buf) + bytes(w.buf)


def parse(data: bytes) -> tuple[dict, int] | None:
    """The first whole message in `data` as a dict (kind, serial, the fields by name, body), and its length; None
    while it is not all there."""
    if len(data) < 16:
        return None
    if data[:1] != b'l':
        raise ValueError('big-endian messages are not read')
    blen, serial, flen = struct.unpack_from('<III', data, 4)
    hend = 16 + flen + (-(16 + flen)) % 8
    if len(data) < hend + blen:
        return None
    r = Reader(data[:hend + blen])
    _, kind, _, _, _, _, fl = r.get('yyyyuua(yv)')
    m = {'kind': kind, 'serial': serial}
    for code, (_, v) in fl:
        if code in FIELDS:
            m[FIELDS[code]] = v
    r.p = hend
    m['body'] = r.get(m.get('sig', '')) if m.get('sig') else []
    return m, hend + blen


def bus_path(addr: str | None = None) -> str:
    """The session bus's socket path from DBUS_SESSION_BUS_ADDRESS ('unix:path=…'); abstract names start with NUL."""
    addr = addr if addr is not None else os.environ.get('DBUS_SESSION_BUS_ADDRESS', '')
    for part in addr.split(';'):
        if part.startswith('unix:'):
            kv = dict(x.split('=', 1) for x in part[5:].split(',') if '=' in x)
            if 'path' in kv:
                return kv['path']
            if 'abstract' in kv:
                return '\0' + kv['abstract']
    if os.environ.get('XDG_RUNTIME_DIR'):
        return os.path.join(os.environ['XDG_RUNTIME_DIR'], 'bus')
    raise OSError('no D-Bus session bus here (DBUS_SESSION_BUS_ADDRESS is not set)')


class Bus:
    """A connection to the session bus: call() waits for its reply, handling the calls that come meanwhile."""

    def __init__(self, handler=None, path: str | None = None):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(path or bus_path())
        self.sock.sendall(b'\0AUTH EXTERNAL ' + str(os.getuid()).encode().hex().encode() + b'\r\n')
        said = self._line()
        if not said.startswith(b'OK'):
            raise OSError(f'the bus refused us: {said!r}')
        self.sock.sendall(b'BEGIN\r\n')
        self.buf, self.serial, self.handler = b'', 0, handler
        self.name = self.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'Hello')[0]

    def _line(self) -> bytes:
        out = b''
        while not out.endswith(b'\r\n'):
            got = self.sock.recv(1)
            if not got:
                raise OSError('the bus closed')
            out += got
        return out

    def send(self, kind: int, fields: dict, sig: str = '', body: tuple = ()) -> int:
        self.serial += 1
        self.sock.sendall(message(kind, self.serial, fields, sig, body))
        return self.serial

    def call(self, dest: str, path: str, iface: str, member: str, sig: str = '', body: tuple = ()) -> list:
        s = self.send(CALL, {'path': path, 'interface': iface, 'member': member, 'dest': dest}, sig, body)
        while True:
            m = self.read()
            if m.get('reply') == s and m['kind'] in (RETURN, ERROR):
                if m['kind'] == ERROR:
                    raise OSError(f"{m.get('error')}: {m['body'][0] if m['body'] else ''}")
                return m['body']
            self.dispatch(m)

    def signal(self, path: str, iface: str, member: str, sig: str = '', body: tuple = ()) -> None:
        self.send(SIGNAL, {'path': path, 'interface': iface, 'member': member}, sig, body)

    def read(self, timeout: float | None = None) -> dict | None:
        """The next message, or None when `timeout` seconds pass with none."""
        while True:
            got = parse(self.buf)
            if got:
                m, n = got
                self.buf = self.buf[n:]
                return m
            self.sock.settimeout(timeout)
            try:
                chunk = self.sock.recv(65536)
            except socket.timeout:
                return None
            finally:
                self.sock.settimeout(None)
            if not chunk:
                raise OSError('the bus closed')
            self.buf += chunk

    def dispatch(self, m: dict | None) -> None:
        """A method call to us: the handler's (sig, body) is the reply; a LookupError from it is UnknownMethod."""
        if not m or m['kind'] != CALL:
            return
        to = {'reply': m['serial'], 'dest': m.get('sender')}
        try:
            if not self.handler:
                raise LookupError(m.get('member'))
            sig, body = self.handler(m)
            self.send(RETURN, to, sig, body)
        except LookupError:
            self.send(ERROR, {**to, 'error': 'org.freedesktop.DBus.Error.UnknownMethod'}, 's',
                      (f"no {m.get('interface')}.{m.get('member')} here",))
