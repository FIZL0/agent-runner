#!/usr/bin/env python3
"""B1212: on a phone, a swipe right on the Settings page opens the sidebar, as on the other pages.

    python3 tests/test_web_settings_swipe.py    (the real page in headless Chromium over DevTools; skipped without it)
"""
from __future__ import annotations

import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

from _check import check, report

from agent_runner import config_settings as CFS  # noqa: E402
from agent_runner import shot as SH  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import fake_repo, in_tmp  # noqa: E402
from test_web_work_swipe import swipe  # noqa: E402
from test_web_work_width import STUB, snapshot  # noqa: E402

DRIVER = """<script>
(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms || 50));
  takeSnap(JSON.parse(JSON.stringify(FAKE))); goView('settings'); await wait(400);
  for (let i = 0; i < 50 && !document.querySelector('#body .setq'); i++) await wait(100);
  window.B1212READY = !!document.querySelector('#body .setq');
})();
</script>"""

# what stops the swipe where the finger lands, for the failure message
WHY = """(x,y)=>{const e=document.elementFromPoint(x,y);return JSON.stringify({el:e&&(e.tagName+'.'+e.className),
  drawerOn:drawerOn(),side:sideways(e),closest:!!(e&&e.closest('input,textarea,select,video,[contenteditable],iframe,dialog,.obpop,.cview,.mic.hold'))})}"""


# T235: still means no scroll glide running, no finite animation (the drawer's spring) and the scroll box not moving
STILL = """(()=>{const b=document.querySelector('#body');const busy=(typeof MO!=='undefined'&&MO.scroll&&MO.scroll.size>0)
  ||document.getAnimations().some(a=>a.playState==='running'&&a.effect&&a.effect.getTiming().iterations!==Infinity);
  return JSON.stringify([busy,b?b.scrollTop:0,S.drawer?1:0])})()"""


def settle(tab: SH.Tab, limit: float = 30) -> None:
    """T235: wait until the page is still (seen the same and not busy on three polls running), not a fixed time:
    under load a glide or a spring outlasts any sleep, and the next swipe or measure then lands mid-move."""
    end, last, same = time.monotonic() + limit, None, 0
    while time.monotonic() < end:
        now = tab.eval(STILL)
        same = same + 1 if now == last and not json.loads(now)[0] else 0
        if same >= 3:
            return
        last = now
        time.sleep(0.05)


def test_phone(tmp: Path) -> None:
    exe = SH.browser()
    if not exe:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    sets = json.dumps(CFS.settings_snapshot(fake_repo(tmp))).replace('&', '&amp;').replace('"', '&quot;')
    stub = STUB.replace("if (String(u).includes('snapshot'))",
                        "if (String(u).includes('settings')) return {ok: true, status: 200, json: async () => JSON.parse(document.querySelector('[data-sets]').dataset.sets)};\n  if (String(u).includes('snapshot'))")
    html = html.replace('<head>', '<head>' + stub.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', DRIVER + '</body>', 1)
    html = html.replace('<head>', f'<head><meta data-sets="{sets}">', 1)
    f = tmp / 'settings.html'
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
        while time.monotonic() < end and not tab.eval('!!window.B1212READY'):
            time.sleep(0.2)
        check(tab.eval('!!window.B1212READY'), 'the page draws the Settings page')
        settle(tab)
        check(tab.eval("S.view==='settings'"), 'Settings is the page shown')
        for y in (300, 500, 700):
            why = tab.eval(f'({WHY})(20,{y})')
            swipe(tab, 15, y, 220)
            check(tab.eval('!!S.drawer'), f'a swipe right from the left edge at y={y} on Settings opens the sidebar', why)
            tab.eval('S.drawer=false;render(true);1')
            settle(tab)
            why = tab.eval(f'({WHY})(120,{y})')
            swipe(tab, 100, y, 220)
            check(tab.eval('!!S.drawer'), f'a mid-screen swipe right at y={y} on Settings opens the sidebar', why)
            tab.eval('S.drawer=false;render(true);1')
            settle(tab)
        chips = tab.eval("[...document.querySelectorAll('#body .workjump [data-workjump]')].map(c=>c.dataset.workjump).join()").split(',')
        for k in chips[1:]:
            tab.eval(f"document.querySelector('#body .workjump [data-workjump=\"{k}\"]').click();1")
            settle(tab)
            for y in (300, 600):
                while y < 800 and tab.eval(f"[...document.querySelectorAll('#body input[type=range]')].some(f=>{{const r=f.getBoundingClientRect();return r.height&&r.top<{y}+40&&r.bottom>{y}-40}})"):
                    y += 30  # a slider keeps its own drag
                why = tab.eval(f'({WHY})(25,{y})')
                swipe(tab, 25, y, 220)
                check(tab.eval('!!S.drawer'), f'on the {k} section a swipe right from the left edge at y={y} opens the sidebar', why)
                tab.eval('S.drawer=false;render(true);1')
                settle(tab)
        # the cause: a touch that starts on a text box was never a swipe, and Settings is mostly boxes
        tab.eval("document.querySelector('#body .workjump [data-workjump=access]').click();1")
        settle(tab)
        box = json.loads(tab.eval("""(()=>{const f=[...document.querySelectorAll('#body input.setlimit:not([type=range]),#body input.fld')]
          .find(f=>{const r=f.getBoundingClientRect();return r.width>40});
          if(!f)return 'null';f.scrollIntoView({block:'center'});const r=f.getBoundingClientRect();return JSON.stringify([r.left+10,r.top+r.height/2])})()"""))
        check(box, 'Settings shows a text box to swipe on')
        if box:
            settle(tab)
            box = json.loads(tab.eval("""(()=>{const f=[...document.querySelectorAll('#body input.setlimit:not([type=range]),#body input.fld')]
              .find(f=>{const r=f.getBoundingClientRect();return r.top>120&&r.bottom<800&&r.width>40});const r=f.getBoundingClientRect();return JSON.stringify([r.left+10,r.top+r.height/2])})()"""))
            tab.eval('document.activeElement&&document.activeElement.blur();1')
            swipe(tab, int(box[0]), int(box[1]), 200)
            check(tab.eval('!!S.drawer'), 'a swipe right that starts on a text box not in use opens the sidebar', box)
            tab.eval('S.drawer=false;render(true);1')
            settle(tab)
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_phone)]))
