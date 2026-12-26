#!/usr/bin/env python3
"""B1130: in a chat on a phone, the top bar and the message box go away while the person reads back up, and come back
when they scroll down again: also for a session whose prompt the page does not read (its whole screen is shown, as
while the agent writes or runs a command), where they never went away before.

    python3 tests/test_web_chat_bars_scroll.py   (the lab's run page, a long example chat, in headless Chromium at
                                                  390px with touch; skipped without chromium or ttyd)
    SHOW=dir python3 tests/test_web_chat_bars_scroll.py   also writes the screenshots there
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

from _check import check, eq, report
from _web import in_tmp

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))

import lab as L  # noqa: E402
from agent_runner import shot as SH  # noqa: E402

STATE = """JSON.stringify({thread: S.thread, slim: FD.slim, whole: FD.whole,
  top: Math.round($('top').getBoundingClientRect().bottom)})"""


def drag(tab: SH.Tab, dy: int, y0: int = 400) -> None:
    """A one-finger drag by dy (more: the finger goes down, toward older lines), in steps."""
    tab.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': 200, 'y': y0}])
    for i in range(1, 11):
        tab.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[{'x': 200, 'y': y0 + dy * i // 10}])
        time.sleep(0.02)
    tab.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
    time.sleep(1.5)  # the glide and the bars' motion end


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


def test_phone_chat(tmp: Path) -> None:
    exe = SH.browser()
    if not exe or not shutil.which('ttyd'):
        print('  (no chromium or no ttyd here: the page test is skipped)')
        return
    snap = json.loads(L.FIXTURE.read_text(encoding='utf-8'))
    for s in snap['sessions']:
        if s['name'] == 'c2':
            s['lab_long'] = 40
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
    try:
        port = SH.devtools_port(prof, proc)
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
            page = next(t for t in json.load(r) if t.get('type') == 'page')
        tab = SH.Tab(page['webSocketDebuggerUrl'])
        tab.call('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=True)
        tab.call('Emulation.setTouchEmulationEnabled', enabled=True, maxTouchPoints=5)
        tab.call('Page.navigate', url=f'http://127.0.0.1:{srv.server_address[1]}/?t={L.TOKEN}')
        check(until(tab, "typeof open==='function'&&!!S.snap"), 'the lab draws the run page')
        tab.eval("open('c2');1")
        check(until(tab, "!!(FD.drawn&&feedScreen()&&feedScreen().t.buffer.active.baseY>20)"), 'the long chat\'s terminal draws')
        time.sleep(1.5)
        o = json.loads(tab.eval(STATE))
        eq([o['thread'], o['slim'], o['whole']], ['c2', False, True], 'the chat is open, its whole screen shown, the bars there')
        check(o['top'] > 40, 'the top bar shows', o)
        shot('open')
        drag(tab, 250)
        o = json.loads(tab.eval(STATE))
        eq(o['slim'], True, 'reading back up, the bars go away')
        check(o['top'] <= 1, 'the top bar is off the screen', o)
        check(tab.eval("getComputedStyle(document.querySelector('.dockwrap .dock')).opacity") == '0', 'and the message box with it (the slim box stands for it)')
        shot('older')
        drag(tab, -150)
        o = json.loads(tab.eval(STATE))
        eq(o['slim'], True, 'scrolling down while still read back keeps the slim row (B1237)')
        drag(tab, -5000)
        o = json.loads(tab.eval(STATE))
        eq(o['slim'], False, 'scrolling down to the end, they come back')
        check(o['top'] > 40, 'the top bar shows again', o)
        shot('newer')
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)
        srv.stop()


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_phone_chat)]))
