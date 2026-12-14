#!/usr/bin/env python3
"""B1144: open a Tools terminal on a live run app (URL as argv[1], e.g. web.url's), speak ttyd's WebSocket through
the /t/KEY/tool-ID proxy as the page does, and print what comes back. Standard library only."""
import base64
import http.client
import json
import os
import socket
import sys
import time
from urllib.parse import urlsplit, parse_qs

u = urlsplit(sys.argv[1])
key = parse_qs(u.query)['t'][0]
host, port = u.hostname, u.port


def req(method, path, body=None):
    c = http.client.HTTPConnection(host, port, timeout=30)
    c.request(method, path, body=body, headers={'Content-Type': 'application/json', 'Origin': f'http://{host}:{port}'} if body else {})
    r = c.getresponse()
    return r.status, r.read()


code, out = req('POST', f'/tools?t={key}', json.dumps({'op': 'term_open', 'where': 'project'}).encode())
j = json.loads(out)
print('open:', code, j)
base = f"/t/{key}/{j['frame']}/"
code, page = req('GET', base)
print('page:', code, len(page))
code, tok = req('GET', base + 'token')
print('token:', code, tok[:80])
token = json.loads(tok)['token']
s = socket.create_connection((host, port), timeout=20)
k = base64.b64encode(os.urandom(16)).decode()
s.sendall((f'GET {base}ws HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
           f'Sec-WebSocket-Key: {k}\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: tty\r\n'
           f'Origin: http://{host}:{port}\r\n\r\n').encode())
got = b''
while b'\r\n\r\n' not in got:
    d = s.recv(65536)
    if not d:
        break
    got += d
print('upgrade:', got.split(b'\r\n')[0])


def frame(p: bytes) -> bytes:
    m = os.urandom(4)
    n = len(p)
    h = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0xfe]) + n.to_bytes(2, 'big'))
    return h + m + bytes(c ^ m[i % 4] for i, c in enumerate(p))


s.sendall(frame(json.dumps({'AuthToken': token, 'columns': 100, 'rows': 30}).encode()))
time.sleep(1)
try:
    s.sendall(frame(b'0echo $TERM $((6*7))\r'))
except OSError as e:
    print('send failed:', e)
s.settimeout(2)
end = time.monotonic() + 8
while time.monotonic() < end:
    try:
        d = s.recv(65536)
    except socket.timeout:
        continue
    except OSError as e:
        print('recv:', e)
        break
    if not d:
        print('CLOSED by the far side')
        break
    got += d
print('bytes:', repr(got[-600:]))
print('RESULT:', 'OK' if b'xterm-256color 42' in got else 'FAIL')
print('close:', req('POST', f'/tools?t={key}', json.dumps({'op': 'term_close', 'id': j['id']}).encode()))
