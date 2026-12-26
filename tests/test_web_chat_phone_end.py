#!/usr/bin/env python3
"""B1246: a long, still-running chat on a phone. Its last line stands above the message box (never under the dock),
and a swipe toward newer lines after reading back brings the terminal down to that last line, above the box.

    python3 tests/test_web_chat_phone_end.py   (the lab's run page, a long working chat, headless Chromium at 390px
                                                with touch; skipped without chromium or ttyd)
    SHOW=dir python3 tests/test_web_chat_phone_end.py   also writes the screenshots there
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from _check import check, report
from _web import in_tmp

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))

import lab as L  # noqa: E402
from agent_runner import shot as SH  # noqa: E402

# the screen bottom of the terminal's last written line, and the top of the dock's first panel
LAST = """(()=>{const f=feedScreen(), b=f.t.buffer.active, r={top:$('feedframe').getBoundingClientRect().top+f.el.getBoundingClientRect().top};let n=FD.foot&&!FD.whole?b.baseY+FD.foot.top-1:b.length-1;
  while(n>0&&!b.getLine(n).translateToString(true).trim())n--;
  const d=[...document.querySelectorAll('#dock .schips, #dock .box, #dock .tcard, #dock .qcard')].map(e=>e.getBoundingClientRect()).filter(x=>x.height>0);
  const s=$('slimbox').getBoundingClientRect();
  return JSON.stringify({slim:FD.slim, whole:FD.whole, end:b.viewportY>=b.baseY, last:Math.round(r.top+(n-b.viewportY+1)*f.cell),
    text:b.getLine(n).translateToString(true).trim(), dock:Math.round(FD.slim?s.bottom-48:Math.min(...d.map(x=>x.top))), cell:f.cell})})()"""


def drag(tab: SH.Tab, dy: int, y0: int = 400) -> None:
    """A one-finger drag by dy (more: the finger goes down, toward older lines), in steps."""
    tab.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': 200, 'y': y0}])
    for i in range(1, 11):
        tab.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[{'x': 200, 'y': y0 + dy * i // 10}])
        time.sleep(0.02)
    tab.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
    time.sleep(1.5)


def until(tab: SH.Tab, expr: str, limit: float = 20) -> bool:
    end = time.monotonic() + limit
    while time.monotonic() < end:
        try:
            if tab.eval(expr):
                return True
        except OSError:
            pass
        time.sleep(0.2)
    return False


def test_phone_end(tmp: Path) -> None:
    exe = SH.browser()
    if not exe or not shutil.which('ttyd'):
        print('  (no chromium or no ttyd here: the page test is skipped)')
        return
    snap = json.loads(L.FIXTURE.read_text(encoding='utf-8'))
    for s in snap['sessions']:
        if s['name'] == 'c1':
            s['lab_long'] = int(os.environ.get('LONG', '40'))
            s['lab_box'] = os.environ.get('BOX', '1') == '1'
    fx = tmp / 'fixture.json'
    fx.write_text(json.dumps(snap), encoding='utf-8')
    srv, _ = L.serve(fx, 0)
    prof = str(tmp / 'chrome')
    proc = subprocess.Popen([exe, *SH.flags(390, 844, False), f'--user-data-dir={prof}', '--remote-debugging-port=0', 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tab = None
    show = os.environ.get('SHOW')

    def shot(name: str) -> None:
        if show:
            Path(show, f'{name}.png').write_bytes(base64.b64decode(tab.call('Page.captureScreenshot', format='png')['data']))

    def last() -> dict:
        return json.loads(tab.eval(LAST))
    try:
        port = SH.devtools_port(prof, proc)
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
            page = next(t for t in json.load(r) if t.get('type') == 'page')
        tab = SH.Tab(page['webSocketDebuggerUrl'])
        tab.call('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=True)
        tab.call('Emulation.setTouchEmulationEnabled', enabled=True, maxTouchPoints=5)
        tab.call('Page.navigate', url=f'http://127.0.0.1:{srv.server_address[1]}/?t={L.TOKEN}')
        check(until(tab, "typeof open==='function'&&!!S.snap"), 'the lab draws the run page')
        tab.eval("open('c1');1")
        check(until(tab, "!!(FD.drawn&&feedScreen()&&feedScreen().t.buffer.active.baseY>20)"), 'the long working chat draws')
        time.sleep(2)
        shot('open')
        o = last()
        print('  opened:', o)
        check(o['last'] <= o['dock'] + 2, 'opened, its last line stands above the message box, not under it', o)
        drag(tab, 300)
        drag(tab, 300)
        shot('older')
        # while read back, the dock grows (a Tasks panel comes, as the chips of a working session do)
        tab.eval("""(()=>{const d=document.createElement('div');d.className='card tcard';d.id='b1246t';d.style.height='120px';d.textContent='Tasks';$('dock').prepend(d);return 1})()""")
        time.sleep(1)
        for i in range(8):
            drag(tab, -60 if i < 4 else -300, 600)
            o = last()
            print('  step', i, o)
            if o['end'] and not o['slim']:
                check(o['last'] <= o['dock'] + 2, f'at its end after swipe {i}, its last line stands above the box', o)
        time.sleep(1)
        shot('back')
        o = last()
        print('  swiped back:', o)
        check(o['end'], 'swiping toward newer lines takes the terminal to its end', o)
        check(o['last'] <= o['dock'] + 2, 'and its last line stands above the box', o)
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)
        srv.stop()


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_phone_end)]))
