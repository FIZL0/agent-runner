#!/usr/bin/env python3
"""T61: the number keys (F686) pressed in a real browser: keys sent through Chromium's own input path
(DevTools Input.dispatchKeyEvent, as a keyboard does), not a made-up KeyboardEvent, open the sidebar's entries;
not while typing in a box, nor with a modifier held.

    python3 tests/test_web_number_keys.py     (the real page in headless Chromium over DevTools; skipped without it)
"""
from __future__ import annotations

import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

from _check import check, eq, report

from agent_runner import shot as SH, web as W  # noqa: E402
from _web import in_tmp  # noqa: E402
from test_web_work_width import snapshot  # noqa: E402

STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async (u, o) => {
  if (String(u).includes('snapshot')) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))};
  return new Promise(() => {}) };
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = """<script>
(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms || 50));
  takeSnap(JSON.parse(JSON.stringify(FAKE))); await wait(300);
  window.T61READY = 1;
})();
</script>"""


def esc(o) -> str:
    return json.dumps(o).replace('&', '&amp;').replace('"', '&quot;')


def press(tab, digit: str, pad: bool = False, mods: int = 0) -> None:
    code = ('Numpad' if pad else 'Digit') + digit
    kc = (96 + int(digit)) if pad else (48 + int(digit))
    for t in ('keyDown', 'keyUp'):
        a = dict(type=t, key=digit, code=code, windowsVirtualKeyCode=kc, modifiers=mods)
        if t == 'keyDown':
            a['text'] = digit
        tab.call('Input.dispatchKeyEvent', **a)
    time.sleep(0.4)


def test_keys(tmp: Path) -> None:
    exe = SH.browser()
    if not exe:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{esc(snapshot())}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'keys.html'
    f.write_text(html, encoding='utf-8')
    prof = str(tmp / 'chrome')
    proc = subprocess.Popen([exe, *SH.flags(1280, 900, False), f'--user-data-dir={prof}', '--remote-debugging-port=0', 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tab = None
    try:
        port = SH.devtools_port(prof, proc)
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
            page = next(t for t in json.load(r) if t.get('type') == 'page')
        tab = SH.Tab(page['webSocketDebuggerUrl'])
        tab.call('Emulation.setDeviceMetricsOverride', width=1280, height=900, deviceScaleFactor=1, mobile=False)
        tab.call('Page.navigate', url=f.as_uri())
        end = time.monotonic() + 30
        while time.monotonic() < end and not tab.eval('!!window.T61READY'):
            time.sleep(0.2)
        check(tab.eval('!!window.T61READY'), 'the page draws Work')
        keys = json.loads(tab.eval("JSON.stringify([1,2,3,4,5,6,7,8,9].map(navKey))"))
        want = [k for k in keys if k]
        check(len(want) >= 3, 'the sidebar has entries for the number keys', keys)
        tab.eval("document.activeElement&&document.activeElement.blur();1")
        for i, k in enumerate(want, 1):
            press(tab, str(i))
            eq(tab.eval('S.view'), k, f'key {i} opens {k}')
        press(tab, '1', pad=True)
        eq(tab.eval('S.view'), want[0], 'number pad 1 opens the first entry')
        press(tab, '2', mods=2)  # Ctrl held
        eq(tab.eval('S.view'), want[0], 'Ctrl+2 leaves the view')
        tab.eval("(()=>{const i=document.createElement('input');i.id='t61box';document.body.appendChild(i);i.focus()})();1")
        press(tab, '2')
        eq(tab.eval('S.view'), want[0], 'a 2 typed in a box leaves the view')
        eq(tab.eval("document.getElementById('t61box').value"), '2', 'the 2 lands in the box')
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_keys)]))
