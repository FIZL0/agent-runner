#!/usr/bin/env python3
"""B1144: the same probe as live_probe.py, through Runner Home over https as a phone reaches it:
argv[1] = Home's https base (https://HOST:PORT), argv[2] = Home's token, argv[3] = project key."""
import base64
import http.client
import json
import os
import socket
import ssl
import sys
import time
from urllib.parse import urlsplit

u = urlsplit(sys.argv[1])
key, proj = sys.argv[2], sys.argv[3]
host, port = u.hostname, u.port
origin = f'https://{host}:{port}'
ctx = ssl.create_default_context()


def req(method, path, body=None):
    c = http.client.HTTPSConnection(host, port, timeout=30, context=ctx)
    h = {'Origin': origin, 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin'} if body else {}
    c.request(method, path, body=body, headers=h)
    r = c.getresponse()
    return r.status, r.read()


code, out = req('POST', f'/p/{proj}/tools?t={key}', json.dumps({'op': 'term_open', 'where': 'project'}).encode())
j = json.loads(out)
print('open:', code, j)
base = f"/p/{proj}/t/{key}/{j['frame']}/"
code, page = req('GET', base)
print('page:', code, len(page))
code, tok = req('GET', base + 'token')
print('token:', code, tok[:80])
token = json.loads(tok)['token']
s = ctx.wrap_socket(socket.create_connection((host, port), timeout=20), server_hostname=host)
k = base64.b64encode(os.urandom(16)).decode()
s.sendall((f'GET {base}ws HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
           f'Sec-WebSocket-Key: {k}\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: tty\r\n'
           f'Origin: {origin}\r\nSec-Fetch-Site: same-origin\r\nSec-Fetch-Mode: websocket\r\n\r\n').encode())
got = b''
while b'\r\n\r\n' not in got:
    d = s.recv(65536)
    if not d:
        break
    got += d
print('upgrade:', got[:400])


def frame(p: bytes) -> bytes:
    m = os.urandom(4)
    n = len(p)
    h = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0xfe]) + n.to_bytes(2, 'big'))
    return h + m + bytes(c ^ m[i % 4] for i, c in enumerate(p))


try:
    s.sendall(frame(json.dumps({'AuthToken': token, 'columns': 100, 'rows': 30}).encode()))
    time.sleep(1)
    s.sendall(frame(b'0echo $TERM $((6*7))\r'))
except OSError as e:
    print('send failed:', e)
s.settimeout(2)
end = time.monotonic() + 8
while time.monotonic() < end:
    try:
        d = s.recv(65536)
    except (socket.timeout, TimeoutError):
        continue
    except OSError as e:
        print('recv:', e)
        break
    if not d:
        print('CLOSED by the far side')
        break
    got += d
print('bytes:', repr(got[-300:]))
print('RESULT:', 'OK' if b'xterm-256color 42' in got else 'FAIL')
print('close:', req('POST', f'/p/{proj}/tools?t={key}', json.dumps({'op': 'term_close', 'id': j['id']}).encode()))
