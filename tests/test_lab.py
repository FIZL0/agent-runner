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
finally:
    srv.stop()
sys.exit(report([]))
