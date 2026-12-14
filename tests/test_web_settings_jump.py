#!/usr/bin/env python3
"""F680: the Settings page has Work's sticky jump bar: one pill per section, a tap lands that section's head just
under the bar, the marked pill follows scroll, and the bar is gone while searching.

    python3 tests/test_web_settings_jump.py     (the real page in headless Chromium over DevTools; skipped without it)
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

from agent_runner import config as CF, shot as SH, web as W  # noqa: E402
from agent_runner import config_settings as CFS
from _web import fake_repo, in_tmp  # noqa: E402
from test_web_work_width import snapshot  # noqa: E402

STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap), SET = JSON.parse(document.currentScript.dataset.set);
window.fetch = async (u, o) => {
  if (String(u).includes('snapshot')) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))};
  if (/settings(\\?|$)/.test(String(u))) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(SET))};
  return new Promise(() => {}) };
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = """<script>
(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms || 50));
  takeSnap(JSON.parse(JSON.stringify(FAKE))); goView('settings'); await wait(300);
  if (!S.set) { S.set = JSON.parse(JSON.stringify(SET)); render(true); await wait(200); }
  window.F680READY = 1;
})();
</script>"""

# where each section's head sits against the bar's bottom, after a tap on its pill
LAND = """(k => { const b = document.getElementById('body'), bar = b.querySelector('.workjump'), h = document.getElementById('set-' + k);
  return JSON.stringify({gap: Math.round(h.getBoundingClientRect().top - bar.getBoundingClientRect().bottom),
    end: b.scrollTop + b.clientHeight >= b.scrollHeight - 2}) })"""
ON = "(document.querySelector('.workjump .chip.on')||{}).dataset?.workjump||''"


def esc(o) -> str:
    return json.dumps(o).replace('&', '&amp;').replace('"', '&quot;')


def test_jump_bar(tmp: Path) -> None:
    exe = SH.browser()
    if not exe:
        print('  (no Chromium here: the page test is skipped)')
        return
    repo = fake_repo(tmp)
    s = CFS.settings_snapshot(repo)
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{esc(snapshot())}" data-set="{esc(s)}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'set.html'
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
        tab.call('Page.navigate', url=f.as_uri())
        end = time.monotonic() + 30
        while time.monotonic() < end and not tab.eval('!!window.F680READY'):
            time.sleep(0.2)
        check(tab.eval('!!window.F680READY'), 'the page draws Settings')
        if os.environ.get('SHOW'):  # a picture of the first screen, to look at
            import base64
            tab.call('Emulation.setDeviceMetricsOverride', width=390, height=2400, deviceScaleFactor=1, mobile=True)
            time.sleep(0.5)
            Path(os.environ['SHOW']).write_bytes(base64.b64decode(tab.call('Page.captureScreenshot', format='png')['data']))
            tab.call('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=True)
            time.sleep(0.3)
        keys = json.loads(tab.eval("JSON.stringify([...document.querySelectorAll('.workjump [data-workjump]')].map(c=>c.dataset.workjump))"))
        check(len(keys) >= 5 and keys[:2] == ['behaviour', 'basics'] and 'upkeep' in keys and keys[-1] == 'file', 'a pill per section, Behaviour (F666) then Basics first, Project file last', keys)
        for k in keys:
            tab.eval(f"document.querySelector('.workjump [data-workjump=\"{k}\"]').click();1")
            time.sleep(1.2)  # the scroll glide ends
            o = json.loads(tab.eval(LAND + f"('{k}')"))
            check(o['end'] or 0 <= o['gap'] <= 24, f'a tap on {k} lands its head under the bar', o)
            if not o['end']:  # at the page's end the last pill is marked, as on Work
                eq(tab.eval(ON), k, f'{k} is marked after the tap')
        check(tab.eval("S.setOpen['#advanced']===true"), 'the Upkeep pill opens Upkeep')
        tab.eval("document.getElementById('body').scrollTop=0;1")
        time.sleep(0.4)
        eq(tab.eval(ON), keys[0], 'scrolled back to the top, the first pill is marked')
        tab.eval(f"(b=>{{b.scrollTop=document.getElementById('set-{keys[1]}').getBoundingClientRect().top-b.getBoundingClientRect().top+b.scrollTop-60}})(document.getElementById('body'));1")
        time.sleep(0.4)
        eq(tab.eval(ON), keys[1], 'scrolled by hand to the second section, its pill is marked')
        tab.eval("S.f.setq='slots';render(true);1")
        time.sleep(0.3)
        eq(tab.eval("!!document.querySelector('.workjump')"), False, 'no bar while searching')
        tab.eval("S.f.setq='';S.setChanged=true;render(true);1")
        time.sleep(0.3)
        eq(tab.eval("!!document.querySelector('.workjump')"), False, 'no bar in Changed')
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_jump_bar)]))
