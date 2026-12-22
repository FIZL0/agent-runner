#!/usr/bin/env python3
"""B1210: a chat whose whole screen is shown (no prompt read), scrolled back with the wheel on a desk-wide page: the bars
go away and the transcript fills the room they left (no empty band at the top or over the box); back at its end the bars
come back and its last line stands fully clear above the message box, its first ones under the top bar.

    python3 tests/test_web_chats_scroll.py   (the lab's run page, a long example chat, headless Chromium at 700px;
                                              skipped without chromium or ttyd)
    SHOW=dir python3 tests/test_web_chats_scroll.py   also writes the screenshots there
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

W, H = 700, 940
# where the frame stands, where the bars are, and the screen's first and last rows with words, on the page
STATE = """(()=>{const f=feedScreen(), fr=$('feedframe').getBoundingClientRect(), rows=[...f.t.element.querySelector('.xterm-rows').children],
  off=fr.top, lit=rows.filter(r=>r.textContent.trim()), box=document.querySelector(FD.slim?'#slimbox [data-slimbox]':'.dock .box').getBoundingClientRect();
  return JSON.stringify({slim:FD.slim, whole:FD.whole, frame:[Math.round(fr.top),Math.round(fr.bottom)],
    bar:Math.round($('top').getBoundingClientRect().bottom), box:Math.round(box.top), cell:f.cell,
    first:Math.round(off+lit[0].getBoundingClientRect().top), last:Math.round(off+lit[lit.length-1].getBoundingClientRect().bottom)})})()"""


def wheel(tab: SH.Tab, dy: int, n: int) -> None:
    for _ in range(n):
        tab.call('Input.dispatchMouseEvent', type='mouseWheel', x=W // 2, y=H // 2, deltaX=0, deltaY=dy)
        time.sleep(0.08)
    time.sleep(1.5)  # the bars' motion and the glide end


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


def test_desk_chat(tmp: Path) -> None:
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
    proc = subprocess.Popen([exe, *SH.flags(W, H, False), f'--user-data-dir={prof}', '--remote-debugging-port=0', 'about:blank'],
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
        tab.call('Emulation.setDeviceMetricsOverride', width=W, height=H, deviceScaleFactor=1, mobile=False)
        tab.call('Page.navigate', url=f'http://127.0.0.1:{srv.server_address[1]}/?t={L.TOKEN}')
        check(until(tab, "typeof open==='function'&&!!S.snap"), 'the lab draws the run page')
        tab.eval("open('c2');1")
        check(until(tab, "!!(FD.drawn&&feedScreen()&&feedScreen().t.buffer.active.baseY>20)"), 'the long chat\'s terminal draws')
        time.sleep(2)
        o = json.loads(tab.eval(STATE))
        eq([o['slim'], o['whole']], [False, True], 'the chat is open, its whole screen shown, the bars there')
        check(o['last'] <= o['box'], 'at its end the last line is fully clear above the message box', o)
        shot('end')
        wheel(tab, -100, 6)
        o = json.loads(tab.eval(STATE))
        eq(o['slim'], True, 'scrolled back, the bars go away')
        check(o['first'] <= o['cell'] * 2, 'the lines fill the top, where the top bar was (no empty band)', o)
        check(o['last'] >= o['box'] - o['cell'] * 2, 'and reach down to the slim box (no empty band over it)', o)
        shot('mid')
        wheel(tab, -300, 60)
        o = json.loads(tab.eval(STATE))
        check(o['first'] >= max(0, o['bar']), 'at its top the first line is fully clear of the top bar', o)
        shot('top')
        wheel(tab, 300, 80)
        o = json.loads(tab.eval(STATE))
        eq(o['slim'], False, 'back at its end the bars come back')
        check(o['last'] <= o['box'], 'and the last line is fully clear above the message box again', o)
        shot('back')
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)
        srv.stop()


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_desk_chat)]))
