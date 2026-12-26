#!/usr/bin/env python3
"""B1219: a chat on a phone. Read back up, the bars go away and the session's lines fill the screen down to the slim
box (no blank band where the message box was), and no line moves when they go or come back; the dock is see-through
between its panels, but the panels (the message box, its chips, the Tasks panel) are solid so their words read (B1236); typed words hide the
placeholder.

    python3 tests/test_web_chat_see_through.py   (the lab's run page, a long example chat, in headless Chromium at
                                                  390px with touch; skipped without chromium or ttyd)
    SHOW=dir python3 tests/test_web_chat_see_through.py   also writes the screenshots there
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

# where the frame stands, and the screen y of one buffer line (the one at the middle of the view)
FRAME = """(()=>{const f=feedScreen(), b=f.t.buffer.active, r=$('feedframe').getBoundingClientRect(),
  pad=f.el.getBoundingClientRect().top, s=$('slimbox').getBoundingClientRect(), d=document.querySelector('.dockwrap .dock').getBoundingClientRect();
  return JSON.stringify({slim:FD.slim, top:Math.round(r.top), bottom:Math.round(r.top+pad+f.t.rows*f.cell), cell:f.cell, slimtop:Math.round(s.bottom-48),
    docktop:Math.round(d.top), y:Math.round(r.top+pad+(LINE-b.viewportY)*f.cell), line:LINE, text:b.getLine(LINE).translateToString(true)})})()"""


def drag(tab: SH.Tab, dy: int, y0: int = 400) -> None:
    """A one-finger drag by dy (more: the finger goes down, toward older lines), in steps."""
    tab.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': 200, 'y': y0}])
    for i in range(1, 11):
        tab.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[{'x': 200, 'y': y0 + dy * i // 10}])
        time.sleep(0.02)
    tab.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
    settle(tab)  # the glide and the bars' motion end


# what moves on the page: the view's line, the bars, the frame, the slim box and any running animation
MOTION = """(()=>{const f=feedScreen(), r=e=>{const x=e&&e.getBoundingClientRect();return x?[Math.round(x.top),Math.round(x.bottom)]:0};
  return JSON.stringify([f&&f.t.buffer.active.viewportY, FD.slim, r($('feedframe')), r($('slimbox')), r(document.querySelector('.dockwrap .dock')),
    getComputedStyle($('slimbox')).opacity, document.getAnimations().filter(a=>a.playState==='running'&&isFinite(a.effect&&a.effect.getComputedTiming().endTime)).length])})()"""


def settle(tab: SH.Tab, limit: float = 30) -> bool:
    """Wait until nothing on the page moves for a while (rather than a fixed sleep, which a loaded machine outruns)."""
    end = time.monotonic() + limit
    last, same = None, 0
    time.sleep(0.2)
    while time.monotonic() < end:
        try:
            now = tab.eval(MOTION)
        except OSError:
            now = None
        same = same + 1 if now is not None and now == last and json.loads(now)[-1] == 0 else 0
        if os.environ.get('T234DBG'):
            print('   settle', now, flush=True)
        if same >= 3:
            return True
        last = now
        time.sleep(0.25)
    return False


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


def see_through(tab: SH.Tab, sel: str) -> dict:
    return json.loads(tab.eval(f"""(()=>{{const e=document.querySelector({json.dumps(sel)});if(!e)return 'null';
      const c=getComputedStyle(e), m=/rgba?\\(([^)]*)\\)/.exec(c.backgroundColor), p=m?m[1].split(/[ ,\\/]+/).filter(Boolean):[];
      return JSON.stringify({{alpha:p.length>3?+p[3]:m?1:0, blur:c.backdropFilter||c.webkitBackdropFilter||''}})}})()"""))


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

    def frame(line: int) -> dict:
        return json.loads(tab.eval(FRAME.replace('LINE', str(line))))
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
        settle(tab)
        shot('open')
        # (2) the panels over the chat let its lines show through, blurred
        for sel, what in (('.main.sess .dockwrap .dock', 'the dock'), ('#dock .box', 'the message box'), ('#dock .schips .chip, #dock .keys button', 'a chip or key over the chat')):
            o = see_through(tab, sel)
            if o is None:
                continue
            if sel == '.main.sess .dockwrap .dock':
                check(o['alpha'] < 1, f'{what} is not solid (B1219)', o)
            else:
                check(o['alpha'] == 1 and 'blur' not in o['blur'], f'{what} is solid, no blur, so its words read over the chat (B1236)', o)
        tab.eval("""(()=>{const d=document.createElement('div');d.className='card tcard';d.id='b1219t';d.textContent='Tasks';$('dock').prepend(d);return 1})()""")
        o = see_through(tab, '#b1219t')
        check(o['alpha'] == 1 and 'blur' not in o['blur'], 'the Tasks panel is solid, no blur, so its text reads over the chat (B1236)', o)
        tab.eval("$('b1219t').remove();1")
        # (1) scrolled up mid-way, the lines reach down to the slim box, and none moved
        drag(tab, 250)
        drag(tab, 200)
        o = frame(0)
        eq(o['slim'], True, 'reading back up, the bars go away')
        mid = int(tab.eval("(()=>{const f=feedScreen(), b=f.t.buffer.active;return b.viewportY+Math.floor(f.t.rows/2)})()"))
        o = frame(mid)
        shot('older')
        check(o['bottom'] >= o['slimtop'] - o['cell'], 'the lines go down to the slim box: no blank band where the box was (B1219)', o)
        check(o['top'] <= o['cell'], 'and up to the top of the screen', o)
        tab.eval("feedSlim(false);1")
        settle(tab)
        n = frame(mid)
        shot('back')
        eq(n['slim'], False, 'the bars come back')
        check(abs(n['y'] - o['y']) <= 1, 'and no line moved when they did', [o['y'], n['y']])
        # (3) typed words hide the placeholder
        tab.eval("""(()=>{const b=document.querySelector('#dock [data-in]');b.focus();b.value='hello there';b.dispatchEvent(new InputEvent('input',{bubbles:true,data:'hello there',inputType:'insertText'}));return 1})()""")
        until(tab, "!document.querySelector('#dock [data-in]').matches(':placeholder-shown')")
        shot('typed')
        eq(tab.eval("document.querySelector('#dock [data-in]').matches(':placeholder-shown')"), False, 'typed words hide the placeholder')
        # the slim box, which shows the placeholder too, is gone once the person types in the box it gave way to
        tab.eval("""(()=>{const b=document.querySelector('#dock [data-in]');b.value='';b.dispatchEvent(new InputEvent('input',{bubbles:true}));b.blur();return 1})()""")
        settle(tab)
        drag(tab, 250)
        drag(tab, 200)
        eq(tab.eval('FD.slim'), True, 'read back up again, the slim box stands for the message box')
        r = json.loads(tab.eval("JSON.stringify(document.querySelector('[data-slimbox]').getBoundingClientRect())"))
        x, y = int(r['x'] + r['width'] / 2), int(r['y'] + r['height'] / 2)
        tab.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': x, 'y': y}])
        tab.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
        time.sleep(0.1)
        tab.call('Input.insertText', text='hello there')
        time.sleep(0.15)
        shot('slimtyped-early')
        until(tab, "document.querySelector('#dock [data-in]').value==='hello there'")
        settle(tab)
        shot('slimtyped')
        o = json.loads(tab.eval("""JSON.stringify({value:document.querySelector('#dock [data-in]').value,
          slim:getComputedStyle($('slimbox')).opacity, vis:getComputedStyle($('slimbox')).visibility})"""))
        eq(o['value'], 'hello there', 'a tap on the slim box gives the box, and the words go in it')
        check(o['vis'] == 'hidden' or o['slim'] == '0', 'and the slim box with its placeholder is gone over them', o)
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)
        srv.stop()


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_phone_chat)]))
