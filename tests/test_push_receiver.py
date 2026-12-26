#!/usr/bin/env python3
"""T176: pushes reach a real (fake) push service over HTTP, encrypted as a device would get them: a Needs you item's
push names its project and item (so a tap opens it), and a run that dies without a stop sends one push when Runner
Home starts it again. No stand-in sender: web_push.post talks to an HTTP server on 127.0.0.1.

    python3 tests/test_push_receiver.py        (a temp config folder; a few seconds)
"""
from __future__ import annotations

import json
import os
import signal
import subprocess as sp
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from _check import check, eq, report

TMP = Path(tempfile.mkdtemp(prefix='t176-'))
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(TMP / 'cfg')
from agent_runner import home as H  # noqa: E402
from agent_runner import web_push as W  # noqa: E402

GOT: list[tuple[str, dict, bytes]] = []


class Receiver(BaseHTTPRequestHandler):
    """The fake push service: keeps each POST and answers 201 Created, as Apple's and Mozilla's do."""

    def do_POST(self):  # noqa: N802
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        GOT.append((self.path, dict(self.headers), body))
        self.send_response(201)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), Receiver)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_address[1]}'
UA_D, UA_PUB = W.new_key()
AUTH = b'r' * 16


def subscribe(path: Path, name: str) -> None:
    """A device's subscription, written as Pusher keeps it (subscribe() takes https only; this service is http)."""
    p = W.Pusher(path)
    p.data['subs'] = [{'endpoint': f'{BASE}/{name}', 'p256dh': W.b64u(UA_PUB), 'auth': W.b64u(AUTH)}]
    p._save()


def opened(body: bytes) -> dict:
    """Decrypt a push as the device does (RFC 8291 aes128gcm)."""
    salt, as_pub, ct = body[:16], body[21:86], body[86:]
    shared = W.mul(UA_D, W.point_of(as_pub))[0].to_bytes(32, 'big')
    ikm = W._hmac(W._hmac(AUTH, shared), b'WebPush: info\0' + UA_PUB + as_pub + b'\1')
    prk = W._hmac(salt, ikm)
    plain = W.gcm_decrypt(W._hmac(prk, b'Content-Encoding: aes128gcm\0\1')[:16],
                          W._hmac(prk, b'Content-Encoding: nonce\0\1')[:12], ct)
    return json.loads(plain[:-1])


def need_push_names_its_item():
    path = TMP / 'home' / W.FILE
    subscribe(path, 'home')
    p = W.Pusher(path)
    GOT.clear()
    W.notice_projects(p, {'alpha': {'project': 'alpha', 'needs': [{'id': 'F1', 'ask': 'Old'}]}})
    eq(W.notice_projects(p, {'alpha': {'project': 'alpha', 'needs': [
        {'id': 'F1', 'ask': 'Old'}, {'id': 'B2', 'label': 'DECIDE', 'ask': 'Pick the colour'}]}}), 1,
       'a new Needs you item sends one push')
    eq(len(GOT), 1, 'the push service got it over HTTP')
    ep, headers, body = GOT[-1]
    eq(ep, '/home', 'at the subscription endpoint')
    eq(headers.get('Content-Encoding'), 'aes128gcm', 'encrypted')
    check(headers.get('Authorization', '').startswith('vapid t='), 'signed with VAPID', headers)
    d = opened(body)
    eq((d.get('url'), d.get('hash'), d.get('need')), ('p/alpha/', 'need-B2', 'B2'),
       'the tap opens that project and that item')
    eq(d.get('body'), 'Pick the colour', 'its line')


def died_run_pushes():
    """B1161c through the real push path: Home's RunWatch with its own push_run_died and web_push.post."""
    from agent_runner.config import Config
    root = TMP / 'gamma'
    root.mkdir()
    sp.run(['git', 'init', '-q', str(root)], check=True)
    (root / 'runner.toml').write_text('', encoding='utf-8')
    os.environ['AGENT_RUNNER_REPO'] = str(root)
    notes = Config(root).notes('run.lock').parent
    notes.mkdir(parents=True, exist_ok=True)
    subscribe(Config(root).notes(W.FILE), 'run')
    subscribe(H.config_dir() / f'home-{W.FILE}', 'home')
    events = notes / 'events.jsonl'
    events.write_text(json.dumps({'kind': 'run started'}) + '\n', encoding='utf-8')
    hold = ('import fcntl,sys,time; f=open(sys.argv[1],"a+"); fcntl.flock(f, fcntl.LOCK_EX); print("up", flush=True); '
            'time.sleep(600)')
    proc = sp.Popen([sys.executable, '-c', hold, str(notes / 'run.lock')], stdout=sp.PIPE, text=True)
    try:
        eq(proc.stdout.readline().strip(), 'up', 'the stand-in run holds its run lock')
        w = H.RunWatch(act=lambda r, n: {'ok': True}, why=lambda since: 'Result: oom-kill',
                       events=lambda r: events, roots=lambda: [(root, 'unless-stopped')], log=lambda s: None)
        GOT.clear()
        eq(w.look(), [], 'a run that is up is left alone')
        eq(GOT, [], 'and pushes nothing')
        proc.send_signal(signal.SIGKILL)
        proc.wait(10)
        eq(w.look(), [root], 'the killed run is started again')
    finally:
        if proc.poll() is None:
            proc.kill()
    eps = sorted(g[0] for g in GOT)
    eq(eps, ['/home', '/run'], "one push to the run's device and one to Home's")
    d = opened(GOT[0][2])
    check('gamma' in d.get('body', '') and 'oom-kill' in d['body'] and 'started it again' in d['body'],
          'the push names the run, the cause and the restart', d)
    eq(w.look(), [], 'started once')
    eq(len(GOT), 2, 'and pushed once')


code = report([need_push_names_its_item, died_run_pushes])
srv.shutdown()
sys.exit(code)
