#!/usr/bin/env python3
"""B1036: the Work page on a wide screen shows Up next under Running now (waiting tasks with what they wait on), and
'Nothing queued' when the queue is empty; B1091: on a phone every section stands in the list.

    python3 tests/test_web_work_upnext.py    (the real page in headless Chromium; skipped without it)
"""
from __future__ import annotations

import json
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
  render(true); await wait(200);
  window.READY = 1;
})();
</script>"""

SEEN = """JSON.stringify((() => {
  const vis = e => !!e && e.getClientRects().length > 0 && getComputedStyle(e).display !== 'none';
  const up = document.getElementById('work-upnext'), now = document.getElementById('work-now');
  const box = up && up.parentElement;
  return {now: vis(now), up: vis(up), text: up && vis(up) ? box.innerText : '',
          pill: [...document.querySelectorAll('.workjump .chip')].map(c => c.innerText)};
})())"""


CHIPS = """(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms || 50)), box = document.getElementById('body'), out = {};
  out.pills = [...document.querySelectorAll('.workjump .chip')].map(c => c.dataset.workjump);
  for (const [k, id] of [['upnext', 'work-upnext'], ['landed', 'work-sidelanded'], ['parked', 'work-sideparked'], ['now', 'work-now']]) {
    const c = document.querySelector(`.workjump [data-workjump="${k}"]`);
    if (!c) { out[k] = 'no chip'; continue }
    c.click(); await wait(1200);
    const h = document.getElementById(id), b = box.getBoundingClientRect(), jb = document.querySelector('.workjump').getBoundingClientRect();
    const r = h && h.getClientRects().length ? h.getBoundingClientRect() : null;
    out[k] = r ? (r.top >= jb.bottom - 1 && r.bottom <= b.bottom ? 'in view' : `out of view: ${Math.round(r.top)} in ${Math.round(jb.bottom)}..${Math.round(b.bottom)}`) : 'not shown';
  }
  return JSON.stringify(out);
})()"""


def page(tmp: Path, snap: dict, width: int, name: str, probe: str = SEEN) -> dict:
    exe = SH.browser()
    html = W.page_html().decode()
    data = json.dumps(snap).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{data}">', 1), 1).replace('</body>', DRIVER + '</body>', 1)
    f = tmp / f'{name}.html'
    f.write_text(html, encoding='utf-8')
    prof = str(tmp / f'chrome-{name}')
    proc = subprocess.Popen([exe, *SH.flags(width, 900, False), f'--user-data-dir={prof}', '--remote-debugging-port=0', 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tab = None
    try:
        port = SH.devtools_port(prof, proc)
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
            pg = next(t for t in json.load(r) if t.get('type') == 'page')
        tab = SH.Tab(pg['webSocketDebuggerUrl'])
        tab.call('Emulation.setDeviceMetricsOverride', width=width, height=900, deviceScaleFactor=1, mobile=width < 500)
        tab.call('Page.navigate', url=f.as_uri())
        end = time.monotonic() + 30
        while time.monotonic() < end and not tab.eval('!!window.READY'):
            time.sleep(0.2)
        time.sleep(0.4)
        res = tab.call('Runtime.evaluate', expression=probe, returnByValue=True, awaitPromise=True)
        return json.loads(res.get('result', {}).get('value'))
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)


def snap_with(queue: list) -> dict:
    s = snapshot()
    s['sessions'] = [{'name': 's1', 'task': 'B90', 'state': 'working', 'title': 'a running task'}]
    s['queue'] = queue
    return s


def test_wide(tmp: Path) -> None:
    if not SH.browser():
        print('  (no Chromium here: the page test is skipped)')
        return
    s = snapshot()
    waiting = [q for q in s['queue'] if q['state'] == 'after'] + [{**s['queue'][2], 'id': 'F5'}]
    o = page(tmp, snap_with(waiting), 1280, 'wait')
    check(o['now'], 'Running now shows', o)
    check(o['up'], 'with only waiting tasks, Up next shows under Running now', o)
    check('F3' in o['text'] and 'F5' in o['text'], 'Up next lists the waiting tasks', o['text'][:300])
    check('B1' in o['text'].replace('F3', ''), 'each says what it waits on', o['text'][:300])
    o = page(tmp, snap_with([]), 1280, 'empty')
    check(o['up'] and 'Nothing queued' in o['text'], "an empty queue shows 'Nothing queued'", o)
    o = page(tmp, snap_with(waiting), 390, 'phone')
    check(o['now'] and o['up'], 'B1091: on a phone Running now and Up next both stand in the list', o)


def test_phone_chips(tmp: Path) -> None:
    """B1058: on a phone the jump chips are Running, Up next, Done and On hold, and each scrolls its section into view."""
    if not SH.browser():
        print('  (no Chromium here: the page test is skipped)')
        return
    s = snap_with([{**snapshot()['queue'][0], 'id': f'Q{i}'} for i in range(12)])
    s['sessions'] = [{'name': f's{i}', 'task': f'B9{i}', 'state': 'working', 'title': 'a running task'} for i in range(5)]
    s['lately'] = [{'id': f'L{i}', 'kind': 'landed', 'title': 'landed', 'at': '2026-11-30T10:00:00Z'} for i in range(8)]
    o = page(tmp, s, 390, 'chips', CHIPS)
    eq(o['pills'], ['now', 'upnext', 'landed', 'parked'], 'four chips: Running, Up next, Done, On hold')
    for k in ('upnext', 'landed', 'parked', 'now'):
        eq(o[k], 'in view', f'the {k} chip scrolls its section into view')


if __name__ == '__main__':
    in_tmp(test_wide)()
    in_tmp(test_phone_chips)()
    raise SystemExit(report([]))
