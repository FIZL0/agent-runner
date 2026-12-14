#!/usr/bin/env python3
"""B1006: the Work (Plan) page on a phone: at a true 390px phone viewport (mobile emulation, touch) nothing pans
sideways, and a sideways swipe on the work list moves the Now / Up next / Landed chip selection.

    python3 tests/test_web_work_swipe.py        (the real page in headless Chromium over DevTools; skipped without it)

The older width check (test_web_work_width.py) asks Chromium for a 375px window, but a headless window is never
narrower than 500px, so it measured 500px; this one sets the device metrics, as a phone's browser lays out.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

from _check import check, eq, report

from agent_runner import shot as SH  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import in_tmp  # noqa: E402
from test_web_work_width import STUB, snapshot  # noqa: E402

DRIVER = """<script>
(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms || 50));
  takeSnap(JSON.parse(JSON.stringify(FAKE))); goView('plan'); await wait(200);
  S.workOpen = {parked: 1}; S.workJump = 'now'; render(true); await wait(200);  // F691: two pills now (Running, Up next): start on the first
  window.B1006READY = 1;
})();
</script>"""

MEASURE = """(() => {
  const d = document.documentElement, b = document.getElementById('body'), W = innerWidth;
  return JSON.stringify({W, doc: [d.scrollWidth, d.clientWidth], body: [b.scrollWidth, b.clientWidth],
    left: Math.round(document.querySelector('.col').getBoundingClientRect().left),
    wide: [...b.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > W + 1 && !e.closest('.workjump'))
      .slice(0, 6).map(e => e.tagName + '.' + e.className + ' ' + Math.round(e.getBoundingClientRect().right))});
})()"""

ON = "(document.querySelector('.workjump .chip.on')||{}).dataset?.workjump||''"
# a point on the work list as it shows now (a jump scrolls it): under the chip bar (F691: a short section can end high up)
PLACE = """(()=>{for(let y=120;y<800;y+=20){const e=document.elementFromPoint(195,y);
  if(e&&e.closest('.worksecs')&&!e.closest('.workjump,.grip'))return JSON.stringify([195,y])}return '[195,500]'})()"""


def swipe(tab: SH.Tab, x: int, y: int, dx: int, dy: int = 0) -> None:
    """A one-finger drag from (x, y) by (dx, dy), in steps, as a phone sends it."""
    tab.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': x, 'y': y}])
    for i in range(1, 7):
        tab.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[{'x': x + dx * i // 6, 'y': y + dy * i // 6}])
        time.sleep(0.02)
    tab.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
    time.sleep(1.2)  # the jump's scroll glide ends


def test_phone(tmp: Path) -> None:
    exe = SH.browser()
    if not exe:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    s = snapshot()  # F669: Up next alone (Now and Landed have rows of their own): more rows, so the list scrolls past each head
    s['queue'] = [{**s['queue'][0], 'id': f'B{20 + i}'} for i in range(10)] + s['queue']
    s['scheduled'] = [{**s['scheduled'][0], 'id': f'R{30 + i}'} for i in range(6)]
    snap = json.dumps(s).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'work.html'
    f.write_text(html, encoding='utf-8')
    prof = str(tmp / 'chrome')
    proc = subprocess.Popen([exe, *SH.flags(390, 844, False), f'--user-data-dir={prof}', '--remote-debugging-port=0', 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tab = None
    try:
        port = SH.devtools_port(prof, proc)
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
            page = next(t for t in json.load(r) if t.get('type') == 'page')
        tab = SH.Tab(page['webSocketDebuggerUrl'])
        tab.call('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=True)
        tab.call('Emulation.setTouchEmulationEnabled', enabled=True, maxTouchPoints=5)
        tab.call('Page.navigate', url=f.as_uri())
        end = time.monotonic() + 30
        while time.monotonic() < end and not tab.eval('!!window.B1006READY'):
            time.sleep(0.2)
        check(tab.eval('!!window.B1006READY'), 'the page draws the Work page')
        time.sleep(0.5)
        o = json.loads(tab.eval(MEASURE))
        if os.environ.get('SHOW'):
            import base64
            Path(os.environ['SHOW']).write_bytes(base64.b64decode(tab.call('Page.captureScreenshot', format='png')['data']))
        eq(o['W'], 390, 'the viewport is a 390px phone')
        eq(o['doc'][0], o['doc'][1], 'at 390px the document is no wider than the screen')
        eq(o['body'][0], o['body'][1], 'and the Work page body does not scroll sideways')
        check(0 <= o['left'] <= 1, 'no left gutter before the page column', o['left'])
        eq(o['wide'], [], 'no element reaches past the right edge')
        x, y = json.loads(tab.eval(PLACE))
        first = tab.eval(ON) or 'upnext'  # F686: Up next shows first when no agent works
        swipe(tab, x + 100, y, -200)
        nxt = tab.eval(ON)
        check(nxt and nxt != first, 'a swipe left on the work list marks the next chip', (first, nxt))
        x, y = json.loads(tab.eval(PLACE))
        swipe(tab, x - 100, y, 200)
        eq(tab.eval(ON), first, 'a swipe right goes back to the previous chip')
        eq(tab.eval('!!S.drawer'), False, 'and opens no drawer')
        x, y = json.loads(tab.eval(PLACE))
        tab.eval("window.WSN=0;{const o=workSwipe;workSwipe=(...a)=>{WSN++;return o(...a)}};1")
        swipe(tab, x, y, 30, -200)
        eq(tab.eval('WSN'), 0, 'an up-and-down drag is a scroll, it moves no chip')
        o = json.loads(tab.eval(MEASURE))
        eq(o['doc'][0], o['doc'][1], 'after the swipes the page still fits')
        # B1014: on the first section a swipe right opens the sidebar; from the left edge it does on any section
        chips = tab.eval("[...document.querySelectorAll('.workjump [data-workjump]')].map(c=>c.dataset.workjump).join()").split(',')
        tab.eval("document.querySelector('.workjump [data-workjump]').click();1")
        time.sleep(1.2)
        x, y = json.loads(tab.eval(PLACE))
        swipe(tab, x - 100, y, 200)
        eq(tab.eval('!!S.drawer'), True, 'a swipe right on the first section opens the sidebar')
        tab.eval('S.drawer=false;render(true);1')
        time.sleep(0.8)
        x, y = json.loads(tab.eval(PLACE))
        swipe(tab, x + 100, y, -200)
        later = tab.eval(ON)
        eq(later, chips[1], 'a swipe left moves to the next section')
        x, y = json.loads(tab.eval(PLACE))
        swipe(tab, 15, y, 220)
        eq(tab.eval('!!S.drawer'), True, 'a swipe right from the left edge on a later section opens the sidebar')
        eq(tab.eval(ON), later, 'and moves no chip')
        tab.eval('S.drawer=false;render(true);1')
        time.sleep(0.8)
        x, y = json.loads(tab.eval(PLACE))
        swipe(tab, x - 100, y, 200)
        eq(tab.eval('!!S.drawer'), False, 'a mid-screen swipe right on a later section opens no sidebar')
        eq(tab.eval(ON), chips[0], 'it moves the chips back one section')
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_phone)]))
