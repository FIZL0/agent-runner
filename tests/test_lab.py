"""F704a: tools/lab.py serves the real run page fed the saved example snapshot, and sees page file changes."""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))

from _check import check, eq, report  # noqa: E402

import lab  # noqa: E402


def get(url: str) -> str:
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.read().decode('utf-8')


fx = json.loads(lab.FIXTURE.read_text(encoding='utf-8'))
running = [s for s in fx['sessions'] if s.get('state') == 'running']
chats = [s for s in fx['sessions'] if s['name'].startswith('c')]
eq(len(running), 3, 'the fixture has 3 busy slots')
check(len(fx['needs']) >= 15, 'the fixture has ~17 Needs you')
check(len(chats) >= 35, 'the fixture has ~38 chats')
eq(len(fx['concepts']), 1, 'the fixture has a waiting concept')

srv, state = lab.serve(port=0)
try:
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    page = get(f'{base}/?t={lab.TOKEN}')
    check('<html' in page.lower() and 'PAGE_PARTS' not in page, 'the page is served, its parts joined')
    snap = json.loads(get(f'{base}/snapshot?t={lab.TOKEN}'))
    eq([s['task'] for s in snap['sessions'] if s.get('state') == 'running'], [s['task'] for s in running],
       "the snapshot is the fixture's")
    eq((len(snap['needs']), len(snap['sessions']), len(snap['concepts'])),
       (len(fx['needs']), len(fx['sessions']), len(fx['concepts'])), 'its Needs you, chats and concept too')
    eq(snap['page'], lab.W.PAGE_PRINT, 'the snapshot names the page served, so the page does not reload for it')
    try:
        goals = json.loads(get(f'{base}/goals?t={lab.TOKEN}'))
    except Exception as e:  # B1042: it raised AttributeError (no run state) and the request failed
        goals = repr(e)
    eq(goals.get('goals') if isinstance(goals, dict) else goals, [], 'B1042: the goals request serves an empty list')
    frame = get(f'{base}/lab')
    for w in ('phone', 'tablet', 'wide'):
        check(f'data-w="{w}"' in frame, f'the width switch has {w}')
    first = get(f'{base}/lab/print')
    check(bool(first), 'the page print is served')
    lab.page_print = lambda: 'changed'  # a page file changed
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and get(f'{base}/lab/print') == first:
        time.sleep(0.1)
    eq(get(f'{base}/lab/print'), 'changed', 'a page change is seen within a second or so')

    # B1103: the lab is contained: All projects, Home and project links stay in it, and actions run nothing real
    page = get(f'{base}/?t={lab.TOKEN}')
    check(lab.HB_LINE not in page and "+'home/', HKEY=\"demo\";" in page, 'B1103: the page names the lab\'s Home')
    hb = page[page.index('const HB=location'):].split(', HKEY')[0]
    import subprocess
    for at, want in (('/', '/home/'), ('/p/agent-runner/lab/x/', '/p/agent-runner/lab/x/home/')):
        js = f'const location={{pathname:{json.dumps(at)}}};{hb};console.log(HB)'
        got = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=20).stdout.strip()
        eq(got, want, f'B1103: at {at}, All projects goes to the lab\'s own Home')
    projects = json.loads(get(f'{base}/home/projects?t={lab.TOKEN}'))
    check(len(projects['projects']) >= 2 and all(p['page'].startswith('p/') for p in projects['projects']),
          'B1103: the lab\'s Home lists its own made-up projects')
    check('HKEY="greeter"' in get(f'{base}/home/p/greeter/?t={lab.TOKEN}'), 'B1103: a project link opens in the lab')
    check('true' in get(f'{base}/home/?t={lab.TOKEN}').split('const HOME_PAGE=')[1][:20], 'B1103: Home is a Home page')
    root = lab.ROOT

    def state() -> tuple:
        git = subprocess.run(['git', 'status', '--porcelain'], cwd=root, capture_output=True, text=True).stdout
        kept = sorted((str(p), p.stat().st_mtime_ns) for d in ('plan', '.runner') if (root / d).exists()
                      for p in (root / d).rglob('*') if p.is_file())
        return git, kept
    before = state()
    bodies = {'/act': {'name': 'plan_add', 'args': {'kind': 'F', 'text': 'lab must not add this'}},
              '/give': {'text': 'x'}, '/queue': {'chat': 'c1', 'q': 'x', 'o': 'y'}, '/device-settings': {'run.slots': 9}}
    for route in ('/act', '/give', '/queue', '/upload', '/speech', '/speech/install', '/recorded', '/tools',
                  '/device-settings', '/access', '/https-offer/on', '/push/subscribe', '/push/seen'):
        req = urllib.request.Request(f'{base}{route}?t={lab.TOKEN}&name=x.txt', method='POST',
                                     data=json.dumps(bodies.get(route, {})).encode())
        with urllib.request.urlopen(req, timeout=10) as r:
            said = json.loads(r.read())
        check(said.get('ok') and 'ran nothing' in said.get('out', ''), f'B1103: POST {route} gets the lab\'s answer')
    eq(state(), before, "B1103: the actions left the repo's git, plan and .runner as they were")

    # B1102: an example chat is live in the lab, not ended
    feed = json.loads(get(f'{base}/feed/c2?t={lab.TOKEN}'))
    check(feed['ok'] and len(feed['entries']) >= 4 and feed['entries'][-1]['kind'] == 'say',
          'B1102: a fixture chat has a feed; c2 (needs a reply) ends on its question')
    eq(json.loads(get(f'{base}/feed/c1?t={lab.TOKEN}'))['entries'][-1]['kind'], 'tool', 'B1102: c1 is working')
    import shutil
    if shutil.which('ttyd'):
        term = json.loads(get(f'{base}/terminal/c2?t={lab.TOKEN}'))
        check(term.get('ok') and term['path'] == f'/t/{lab.TOKEN}/c2/', 'B1102: its terminal is there, so the chat '
              'screen shows a session, not "This chat has ended"')
        check('<html' in get(f'{base}{term["path"]}').lower(), "B1102: the lab serves the chat's terminal page")
    else:
        print('  skip B1102 terminal: no ttyd on this machine')
    lines = subprocess.run([sys.executable, str(Path(lab.__file__)), '--chat', 'c2'], input='', capture_output=True,
                           text=True, timeout=20).stdout
    check('Shall I make the change' in lines, 'B1102: the chat terminal draws the example lines')
finally:
    srv.stop()
sys.exit(report([]))
