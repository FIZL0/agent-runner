#!/usr/bin/env python3
"""F767f: status and the run page list the merge queue in order with each entry's state, in place of Finishing up,
and how many gates run at once.

    python3 tests/test_ui_merge_queue.py [--fixture OUT]   OUT: the lab's busy snapshot with a 5-entry queue (for run shot)"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _check import check, eq, report, ROOT  # noqa: E402

from agent_runner import merge_queue as MQ, ui_model_mqueue as Q  # noqa: E402

NOW = 1_800_000_000.0
FIVE = {'gates': 3, 'entries': [
    {'id': 'B1', 'state': 'passed', 'since': None},
    {'id': 'F2', 'state': 'testing', 'since': NOW - 4 * 60},
    {'id': 'F3', 'state': 'passed', 'since': None},
    {'id': 'C4', 'state': 'testing', 'since': NOW - 30},
    {'id': 'B5', 'state': 'repair', 'since': None, 'repairing': True}]}
TITLES = {'B1': 'Fix the red main', 'F2': 'Show the queue', 'F3': 'A third', 'C4': 'Tidy', 'B5': 'Broken one'}


def test_rows():
    q = Q.merge_queue_rows({'merge_queue': FIVE}, TITLES, NOW)
    eq([r['id'] for r in q['rows']], ['B1', 'F2', 'F3', 'C4', 'B5'], 'rows keep the queue order')
    eq([r['words'] for r in q['rows']], ['Passed, landing', 'Gate running 4 min', 'Passed, waits for the one ahead',
                                         'Gate running 0 min', 'Being repaired'], 'each entry says its state')
    eq((q['gates'], q['running']), (3, 2), 'how many gates at once and how many run')
    eq(q['rows'][1]['title'], 'Show the queue', 'titles come from the plan')
    eq(Q.merge_queue_rows({}, {}, NOW), {'rows': [], 'gates': 0, 'running': 0}, 'no queue: no rows')


def test_status_lines():
    lines = Q.merge_queue_lines({'merge_queue': FIVE}, TITLES, NOW)
    eq(lines[0], 'merge queue: 5 in order, 2 of 3 gates running', 'status heading names the gates at once')
    eq(lines[2], '  2. F2 Show the queue: Gate running 4 min', 'status line per entry')
    eq(Q.merge_queue_lines({}, {}), [], 'no queue: no status lines')


def test_queue_run_state():
    from agent_runner import merge_run as MR

    class Pool:
        size = 3

    r = MR.QueueRun.__new__(MR.QueueRun)
    import threading
    r.queue, r.pool, r.started, r.lock = MQ.MergeQueue(), Pool(), {'A': NOW}, threading.RLock()
    r.waiting = []  # F852: entries waiting for a free gate
    r.queue.add('A')
    r.queue.add('B')
    r.queue.to_test()
    r.queue.evicted.append('Z')
    st = r.state()
    eq([(e['id'], e['state']) for e in st['entries']], [('A', 'testing'), ('B', 'testing'), ('Z', 'repair')],
       'QueueRun.state gives entries in order, repairs last')
    eq(st['entries'][0]['since'], NOW, 'a running gate carries its start')
    eq(st['gates'], 3, 'the pool size is the gates at once')


def test_page():
    js = (ROOT / 'agent_runner' / 'page' / '076-status.js').read_text()
    work = (ROOT / 'agent_runner' / 'page' / '145-work.js').read_text()
    check('function queueHTML(' in js and 'queueHTML(mq)' in work, "the run page draws the Merge queue (F927: in Work's Running now)")
    check("'Finishing up'" in js, 'with no queue the page keeps Finishing up')


def fixture(out: Path) -> None:
    snap = json.loads((ROOT / 'tests' / 'fixtures' / 'lab' / 'busy.json').read_text())
    now = time.time()
    mq = json.loads(json.dumps(FIVE))
    for e in mq['entries']:
        if e['since']:
            e['since'] = now - (NOW - e['since'])
    snap['merge_queue'] = Q.merge_queue_rows({'merge_queue': mq}, TITLES, now)
    out.write_text(json.dumps(snap))


if __name__ == '__main__':
    if '--fixture' in sys.argv:
        fixture(Path(sys.argv[sys.argv.index('--fixture') + 1]))
        sys.exit(0)
    sys.exit(report([test_rows, test_status_lines, test_queue_run_state, test_page]))
