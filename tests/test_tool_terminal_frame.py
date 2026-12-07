#!/usr/bin/env python3
"""B903: a Tools page terminal (tool-ID) opened in the run page attaches to its ttyd, not 'is not a session', and the
no-terminal view carries the terminal's look."""
from __future__ import annotations

import subprocess
import sys
import time

from _check import check, eq, report

from agent_runner import tools_terminal as TT, web as W


def test_tool_frame() -> None:
    terms = W.Terminals('tok', 8123, '127.0.0.1')
    proc = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])
    try:
        TT._terms['abc'] = TT.TtydTerm(proc, 9999, 'home')
        got = terms.open('tool-abc')
        check(got['ok'], f'a live tool terminal attaches: {got}')
        eq(got.get('path'), '/t/tok/tool-abc/', 'it is served under its own path')
        check(got.get('look') in ('dark', 'light'), 'it has the terminal look')
        gone = terms.open('tool-nope')
        check(not gone['ok'] and 'is not a session' not in gone['out'], f'an ended one says so: {gone}')
        check(gone.get('look') in ('dark', 'light'), 'the none view has the terminal look')
        check(W.no_session('xyz').get('look') in ('dark', 'light'), 'no_session has the terminal look')
    finally:
        TT._terms.pop('abc', None)
        proc.kill()
        proc.wait()


PROBE = (b"<script>setTimeout(function(){document.getElementById('terminal-container').style.height='70%';"
         b"var t=window.term;for(var i=0;i<80;i++)t.write('line '+i+'\\r\\n')},2000);"
         b"setTimeout(function(){var t=window.term,e=t.element,p=document.createElement('pre'),"
         b"v=e.querySelector('.xterm-viewport');p.id='probe';"
         b"p.textContent='PROBE '+t.rows+' '+e.querySelector('.xterm-screen').offsetHeight+' '"
         b"+v.clientHeight+' '+(v.scrollHeight-v.scrollTop-v.clientHeight);document.body.appendChild(p)},4000)</script></body>")


def test_rows_fit_the_frame() -> None:
    """B1017: with the Tools terminal's ttyd settings, the xterm's drawn rows fit in its frame at every height, so the
    cursor line after output is never below the visible area."""
    import re
    import shutil
    import socket
    import tempfile
    import urllib.request
    from pathlib import Path
    from agent_runner import session_frame
    ttyd, chrome = shutil.which('ttyd'), shutil.which('chromium') or shutil.which('chromium-browser')
    if not ttyd or not chrome:
        print('  skip: needs ttyd and chromium')
        return
    with socket.create_server(('127.0.0.1', 0)) as s:
        port = s.getsockname()[1]
    tmp = Path(tempfile.mkdtemp(prefix='b1017-'))
    opts = session_frame.ttyd_options('dark')
    plain = subprocess.Popen([ttyd, '-p', str(port), '-i', '127.0.0.1', *opts, 'sh'],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        page = b''
        for _ in range(50):
            try:
                page = urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=2).read()
                break
            except OSError:
                time.sleep(0.1)
    finally:
        plain.kill()
        plain.wait()
    check(b'<head>' in page, 'ttyd served its page')
    index = tmp / 'index.html'
    index.write_bytes(TT.with_fit(page).replace(b'</body>', PROBE, 1))
    proc = subprocess.Popen([ttyd, '-p', str(port), '-i', '127.0.0.1', '-I', str(index), *opts, 'sh'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.5)
        for h in (300, 440, 640):
            out = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--user-data-dir={tmp / str(h)}',
                                  f'--window-size=500,{h}', '--virtual-time-budget=5000', '--dump-dom',
                                  f'http://127.0.0.1:{port}/'], capture_output=True, text=True, timeout=60).stdout
            m = re.search(r'PROBE (\d+) (\d+) (\d+) (-?\d+)', out)
            check(m is not None, f'the probe ran at height {h}')
            if m:
                rows, drawn, shown, below = map(int, m.groups())
                check(rows > 0 and drawn <= shown + 1, f'at height {h}, shrunk, the {rows} rows ({drawn}px) fit the frame ({shown}px)')
                check(below <= 1, f'at height {h} the scrollbar is at the bottom after output ({below}px below)')
    finally:
        proc.kill()
        proc.wait()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(report([test_tool_frame, test_rows_fit_the_frame]))
