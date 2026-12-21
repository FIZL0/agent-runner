"""F821: the tray icon (agent_runner/tray.py), its D-Bus wire (agent_runner/dbus_wire.py) and the mini run page
(page/193-mini.*).

    python3 tests/test_tray.py   (the bus part needs a session bus, the page part headless Chromium; each skipped without)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

from _check import check, eq, report

from agent_runner import dbus_wire as D  # noqa: E402
from agent_runner import tray as T  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import in_tmp  # noqa: E402

SNAP = {'up': True, 'project': 'demo', 'slots': 3, 'run': {'state': 'Running', 'say': '2/3 working', 'tone': 'ok', 'paused': False},
        'sessions': [{'name': 'c1', 'task': '', 'title': 'Chat', 'state': 'live'},
                     {'name': 's1', 'task': 'F1', 'title': 'Board page', 'state': 'running', 'minutes': 12},
                     {'name': 's2', 'task': 'B2', 'title': 'Fix the merge retry', 'state': 'merging', 'minutes': 3},
                     {'name': 's3', 'task': '', 'title': '', 'state': 'idle'}],
        'needs': [{'id': 'F9', 'label': 'DECIDE', 'ask_short': 'Should automatic releases skip late tasks?',
                   'answers': [{'label': 'Yes (recommended)', 'value': 'Yes'}, {'label': 'No', 'value': 'No'}]}]}


def test_wire() -> None:
    eq(D.split('sa{sv}(ii)ay'), ['s', 'a{sv}', '(ii)', 'ay'], 'a signature splits into its complete types')
    sig = 'yusoba{sv}a(iiay)(sa(iiay)ss)u(ia{sv}av)'
    body = (7, 300, 'héllo', '/a/b', True, {'x': ('s', 'y'), 'n': ('i', -4)}, [(2, 2, b'\1\2\3\4')],
            ('', [], 'Title', 'Line'), 5, (0, {'k': ('b', False)}, [('(ia{sv}av)', (1, {'label': ('s', 'A')}, []))]))
    msg = D.message(D.CALL, 9, {'path': '/p', 'interface': 'i.f', 'member': 'M', 'dest': 'd.e'}, sig, body)
    eq(len(msg) % 1 == 0 and D.parse(msg[:10]), None, 'a part of a message is not read yet')
    m, n = D.parse(msg + b'rest')
    eq(n, len(msg), 'its length is the whole message')
    eq((m['kind'], m['serial'], m['path'], m['member'], m['sig']), (D.CALL, 9, '/p', 'M', sig), 'the header reads back')
    got = m['body']
    eq(got[:5], [7, 300, 'héllo', '/a/b', True], 'the plain values read back')
    eq(got[5], {'x': ('s', 'y'), 'n': ('i', -4)}, 'a dict of variants reads back')
    eq(got[6], [(2, 2, b'\1\2\3\4')], 'an icon pixmap reads back')
    eq(got[9][2][0], ('(ia{sv}av)', (1, {'label': ('s', 'A')}, [])), 'a menu item in a variant reads back')
    eq(D.bus_path('unix:path=/run/user/1/bus,guid=x'), '/run/user/1/bus', 'the bus path from its address')
    eq(D.bus_path('unix:abstract=/tmp/dbus-1'), '\0/tmp/dbus-1', 'an abstract bus address')


def test_look() -> None:
    lk = T.look(SNAP)
    eq((lk['state'], lk['running'], lk['needs']), ('needs', 2, 1), 'two tasks run, one need: the icon says needs')
    eq(lk['text'], '2▶ 1!', "Waybar's count")
    check('F1 Board page (12m)' in lk['lines'] and 'B2 Fix the merge retry (merging)' in lk['lines'], 'the tooltip lists the running tasks', lk['lines'])
    check('1 needs you' in lk['lines'], 'and how many need you', lk['lines'])
    calm = T.look({**SNAP, 'needs': [], 'run': {**SNAP['run'], 'paused': True}})
    eq(calm['state'], 'paused', 'paused, nothing waiting: grey')
    eq(T.look({})['state'], 'off', 'no run: off')
    w = json.loads(T.waybar_line(lk))
    eq((w['class'], w['text']), ('needs', '2▶ 1!'), "Waybar's line: its class and text")
    check(w['tooltip'].startswith('demo: Running · 2/3 working'), 'and its tooltip', w['tooltip'])
    px = T.pixmap(22, T.TINTS['running'])
    eq(len(px), 22 * 22 * 4, 'the icon is ARGB32, 22 by 22')
    check(px[:4] == b'\0\0\0\0' and px[(11 * 22 + 11) * 4] == 255, 'clear at the corner, solid at the middle')


def test_urls_and_popup(tmp: Path) -> None:
    f = tmp / 'web.url'
    f.write_text('http://100.1.2.3:4000/?t=K http://127.0.0.1:4000/?t=K\n', encoding='utf-8')
    eq(T.page_url(f), 'http://127.0.0.1:4000/?t=K', 'the loopback address of the run page')
    eq(T.page_url(tmp / 'none'), '', 'no run: no address')
    eq(T.mini_url('http://127.0.0.1:4000/?t=K'), 'http://127.0.0.1:4000/?t=K&mini=1', 'the mini run page keeps the key')
    eq(T.with_path('http://h:1/?t=K', '/snapshot'), 'http://h:1/snapshot?t=K', 'the snapshot with the key')
    which = lambda n: f'/usr/bin/{n}' if n in ('chromium', 'hyprctl') else None  # noqa: E731
    a = T.popup_argv('U', env={}, which=which, data_dir='/d')
    eq(a[:2], ['chromium', '--app=U'], 'a Chromium app window')
    check('--user-data-dir=/d' in a, 'with its own profile, so it is a process of its own')
    h = T.popup_argv('U', env={'HYPRLAND_INSTANCE_SIGNATURE': 'x'}, which=which)
    eq(h[:3], ['hyprctl', 'dispatch', 'exec'], 'on Hyprland, Hyprland starts it')
    check(h[3].startswith('[float;size 380 560;move ') and '--app=U' in h[3], 'floating, small, under the bar', h[3])
    eq(T.popup_argv('U', env={}, which=lambda n: None), [], 'no Chromium: the default browser')


class FakeBus:
    def __init__(self, handler):
        self.handler, self.signals, self.calls = handler, [], []

    def call(self, *a):
        self.calls.append(a)
        return []

    def signal(self, *a):
        self.signals.append(a[2])


def test_tray_handler() -> None:
    did, popup = [], type('P', (), {'toggle': lambda s, u: did.append(('popup', u)), 'close': lambda s: False})()
    t = T.Tray(bus_factory=FakeBus, url_of=lambda: 'http://h:1/?t=K', snap_of=lambda u: SNAP,
               act_of=lambda u, n, a: did.append((n, a)) or {'ok': True}, popup=popup)
    eq(t.bus.calls[0][3], 'RequestName', 'it takes its StatusNotifierItem name')
    t.refresh()
    check('NewIcon' in t.bus.signals and 'NewToolTip' in t.bus.signals and 'LayoutUpdated' in t.bus.signals,
          'a change of look tells the host', t.bus.signals)
    n = len(t.bus.signals)
    t.refresh()
    eq(len(t.bus.signals), n, 'no change: no signal')
    sig, (props,) = t.handle({'path': T.ITEM_PATH, 'interface': T.PROPS, 'member': 'GetAll', 'body': [T.SNI]})
    eq((sig, props['Status'], props['Menu']), ('a{sv}', ('s', 'NeedsAttention'), ('o', T.MENU_PATH)), 'its properties')
    t.handle({'path': T.ITEM_PATH, 'interface': T.SNI, 'member': 'Activate', 'body': [0, 0]})
    eq(did[-1], ('popup', 'http://h:1/?t=K&mini=1'), 'a left click opens the mini run page')
    sig, (rev, (root, _, kids)) = t.handle({'path': T.MENU_PATH, 'interface': T.MENU, 'member': 'GetLayout', 'body': [0, -1, []]})
    labels = [k[1][1].get('label', ('s', '-'))[1] for k in kids]
    check('Pause' in labels and 'Slot +1' in labels and 'Open the run page' in labels and 'F1 Board page (12m)' in labels,
          'the right-click menu: running tasks and the quick actions', labels)
    pause = next(k[1][0] for k in kids if k[1][1].get('label', ('s', ''))[1] == 'Pause')
    t.handle({'path': T.MENU_PATH, 'interface': T.MENU, 'member': 'Event', 'body': [pause, 'clicked', ('i', 0), 0]})
    eq(did[-1], ('run_control', {'key': 'pause'}), 'Pause in the menu pauses the run')
    quit_id = next(k[1][0] for k in kids if k[1][1].get('label', ('s', ''))[1].startswith('Quit'))
    t.handle({'path': T.MENU_PATH, 'interface': T.MENU, 'member': 'Event', 'body': [quit_id, 'clicked', ('i', 0), 0]})
    check(t.done, 'Quit ends the tray icon')
    try:
        t.handle({'path': T.ITEM_PATH, 'interface': 'x.y', 'member': 'Nope', 'body': []})
        check(False, 'an unknown call is refused')
    except LookupError:
        pass


def test_live_bus() -> None:
    """On a real session bus: the icon's name answers its properties and menu to another connection."""
    try:
        D.bus_path()
        other = D.Bus()
    except OSError as e:
        print(f'  (no session bus here: {e}; the live part is skipped)')
        return
    t = T.Tray(url_of=lambda: '', snap_of=lambda u: SNAP, act_of=lambda *a: {'ok': True},
               popup=type('P', (), {'toggle': lambda s, u: None, 'close': lambda s: False})())
    t.register = lambda: None  # not in the person's real tray
    th = threading.Thread(target=t.serve, kwargs={'poll': 0.2}, daemon=True)
    th.start()
    time.sleep(0.5)
    props = other.call(t.name, T.ITEM_PATH, T.PROPS, 'GetAll', 's', (T.SNI,))[0]
    eq(props['Id'], ('s', 'agent-runner'), 'its Id over the bus')
    eq(props['ToolTip'][1][2], 'demo: Running · 2/3 working', 'its tooltip over the bus')
    rev, (_, _, kids) = other.call(t.name, T.MENU_PATH, T.MENU, 'GetLayout', 'iias', (0, -1, []))
    check(len(kids) > 5, 'its menu over the bus', kids)
    t.done = True
    th.join(3)
    other.sock.close()
    t.bus.sock.close()


def test_mini_page(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    snap = {**SNAP, 'boot': 'b', 'at': 1, 'status': [], 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'controls': U.controls(), 'queue': [], 'shelved': []}
    stub = ("<script>const FAKE=JSON.parse(document.currentScript.dataset.snap);window.fetch=async(u,o)=>String(u).includes('snapshot')"
            "?{ok:true,status:200,json:async()=>JSON.parse(JSON.stringify(FAKE))}:new Promise(()=>{});"
            "window.EventSource=class{addEventListener(){}close(){}};</script>")
    driver = ("<script>setTimeout(()=>{const m=document.getElementById('mini'),o={shown:!!m&&getComputedStyle(m).display!=='none',"
              "text:m?m.innerText:'',wide:document.documentElement.scrollWidth>innerWidth,"
              "others:[...document.body.children].filter(e=>e.id!=='mini'&&e.id!=='toast'&&e.tagName!=='SCRIPT'&&getComputedStyle(e).display!=='none').map(e=>e.id||e.tagName)};"
              "const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(o);document.body.appendChild(p)},1500)</script>")
    html = W.page_html().decode()
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    data = json.dumps(snap).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + stub.replace('<script>', f'<script data-snap="{data}">', 1), 1)
    html = html.replace('</body>', driver + '</body>', 1)
    f = tmp / 'mini.html'
    f.write_text(html, encoding='utf-8')
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=380,560', f'--user-data-dir={tmp / "chrome"}',
           '--virtual-time-budget=5000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri() + '?t=K&mini=1'], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the mini run page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check(o['shown'], 'the mini run page shows')
    eq(o['others'], [], 'and nothing of the whole page beside it')
    for want in ('F1 Board page', '12m', 'Needs you (1)', 'Should automatic releases skip late tasks?', 'Yes (recommended)',
                 'Pause', 'Slot +', 'New chat', 'Run page'):
        check(want.lower() in o['text'].lower(), f'it shows {want!r}', o['text'])
    check(not o['wide'], 'nothing runs sideways at 380px')
    if os.environ.get('F821_SHOT'):
        for dark in (False, True):
            out = Path(os.environ['F821_SHOT']) / f'mini{"-dark" if dark else ""}.png'
            subprocess.run([*cmd, *(['--force-dark-mode', '--blink-settings=preferredColorScheme=0'] if dark else []),
                            f'--screenshot={out}', f.as_uri() + '?t=K&mini=1'], capture_output=True, timeout=120)


if __name__ == '__main__':
    raise SystemExit(report([test_wire, test_look, in_tmp(test_urls_and_popup), test_tray_handler, test_live_bus, in_tmp(test_mini_page)]))
