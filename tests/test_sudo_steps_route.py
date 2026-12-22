#!/usr/bin/env python3
"""T186 (F797 follow-up): POST /sudo-steps driven over HTTP, with a stand-in sudo on PATH; afterwards the password is
in no answer, no file under the project or the run's notes, and nothing the server wrote to stdout or stderr.

    python3 tests/test_sudo_steps_route.py
"""
from __future__ import annotations

import contextlib
import http.client
import io
import json
import os
import stat
import sys
import tempfile
from pathlib import Path
from unittest import mock

from _check import check, eq, report
from _web import fake_repo

from agent_runner import state as S  # noqa: E402
from agent_runner import web as W  # noqa: E402

PW = 'sentinel-sudo-route-7f3a'
FAKE_SUDO = f"""#!/bin/sh
[ "$1 $2" = '-k -A' ] || {{ echo "no -k -A" >&2; exit 9; }}
shift 2
pw=$("$SUDO_ASKPASS")
[ "$pw" = '{PW}' ] || {{ echo "sudo: wrong password $pw" >&2; exit 1; }}
exec "$@" 3<&-
"""


def request(port: int, body: dict, **headers) -> tuple[int, str]:
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=60)
    h = {'Content-Type': 'application/json', 'Origin': f'http://127.0.0.1:{port}'}
    h.update({k.replace('_', '-'): v for k, v in headers.items()})
    c.request('POST', '/sudo-steps?t=tok', body=json.dumps(body), headers=h)
    r = c.getresponse()
    return r.status, r.read().decode()


def leaks(root: Path) -> list[str]:
    """Every file under root whose bytes hold the password."""
    out = []
    for p in root.rglob('*'):
        try:
            if p.is_file() and not p.is_symlink() and PW.encode() in p.read_bytes():
                out.append(str(p))
        except OSError:
            pass
    return out


def test_route() -> None:
    if os.name == 'nt':
        print('skipped: the steps run through bash')
        return
    with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as bt:
        tmp = Path(t).resolve()
        repo = fake_repo(tmp)
        S.init(repo)
        b = Path(bt)  # the stand-in sudo holds the password: kept apart from the searched folder
        (b / 'sudo').write_text(FAKE_SUDO)
        (b / 'sudo').chmod(stat.S_IRWXU)
        mark = tmp / 'ran'
        asks = S.C.notes('uploads', 'x').parent.parent / 'asks'
        asks.mkdir(parents=True, exist_ok=True)
        (asks / 'F1.json').write_text(json.dumps({
            'summary': 'Install the thing', 'expect': ['all good'],
            'steps': [{'text': 'Run it', 'cmd': f'sudo touch {mark} && echo all good', 'on': 'this machine'}]}))
        (asks / 'B2.json').write_text(json.dumps({
            'summary': 'Fails', 'steps': [{'text': 'Run it', 'cmd': 'sudo false', 'on': 'this machine'}]}))
        err, out = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {'PATH': f'{b}:{os.environ["PATH"]}'}), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            srv = W.serve('tok', 0, '127.0.0.1')
            port = srv.server_address[1]
            try:
                got = [request(port, {'tid': 'F1', 'password': PW}),
                       request(port, {'tid': 'B2', 'password': PW}),
                       request(port, {'tid': 'F1', 'password': PW + '-wrong'}),
                       request(port, {'tid': 'F1', 'password': PW}, X_Forwarded_For='100.64.0.5'),
                       request(port, {'tid': 'F1', 'password': PW}, Origin='http://evil.example')]
            finally:
                srv.shutdown()
                srv.server_close()
        (c1, a1), (c2, a2), (c3, a3), (c4, a4), (c5, a5) = got
        r1 = json.loads(a1)
        eq((c1, r1['ok']), (200, True), 'the steps ran with the right password: ' + a1)
        check(mark.exists(), 'the listed command ran under the stand-in sudo')
        eq(r1['expect'], [{'text': 'all good', 'seen': True}], "'What you should see' is checked")
        eq((c2, json.loads(a2)['ok']), (200, False), 'a failing step answers not ok')
        r3 = json.loads(a3)
        eq((c3, r3['ok']), (200, False), 'a wrong password is refused')
        check('***' in a3, 'the typed password is masked in the step output', a3)
        eq(c4, 403, 'refused over plain http from another host')
        eq(c5, 403, 'refused from another page')
        for i, a in enumerate((a1, a2, a3, a4, a5)):
            check(PW not in a, f'answer {i + 1} holds no password')
        check(PW not in err.getvalue() + out.getvalue(), 'the server printed no password')
        eq(leaks(tmp), [], 'no file under the project, its notes or the run state holds the password')


if __name__ == '__main__':
    sys.exit(report([test_route]))
