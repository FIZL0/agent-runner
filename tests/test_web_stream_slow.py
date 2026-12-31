"""B901: while one stream builds a slow snapshot, other streams get the last one at once.

    python3 tests/test_web_stream_slow.py
"""
from __future__ import annotations

import threading
import time

from _check import check, report

from agent_runner import web as W  # noqa: E402

gate, calls = threading.Event(), []


def make():
    calls.append(1)
    if len(calls) > 1:
        gate.wait(10)
    return {'n': len(calls)}


snaps = W.Snapshots(make)
first = snaps.get()
check('"n": 1' in first, 'first build')
snaps.fresh()
t = threading.Thread(target=snaps.get)
t.start()
deadline = time.monotonic() + 5
while len(calls) < 2 and time.monotonic() < deadline:
    time.sleep(0.01)
start = time.monotonic()
other = snaps.get()
check(time.monotonic() - start < 1, 'other stream not blocked')
check(other == first, 'other stream gets the last snapshot')
gate.set()
t.join(5)
check('"n": 2' in snaps.get(), 'build lands')

# B1299a: a build that began before a press (fresh) is not kept as the current snapshot
state, started, release = {'v': 'old'}, threading.Event(), threading.Event()


def slow():
    seen = state['v']  # read at the start, as the real maker reads the run's state
    started.set()
    release.wait(10)
    return {'v': seen}


s2 = W.Snapshots(slow)
release.set()
s2.get()
release.clear()
s2.fresh()
started.clear()
t = threading.Thread(target=s2.get)
t.start()
check(started.wait(5), 'slow build began')
state['v'] = 'new'  # the press lands while the build runs
s2.fresh()
release.set()
t.join(10)
got = s2.get()
check('"new"' in got, f'no stream gets the state from before the press: {got}')
import json as _json
seq1 = _json.loads(got).get('seq', 0)
state['v'] = 'newer'
s2.fresh()
seq2 = _json.loads(s2.get()).get('seq', 0)
check(seq2 > seq1 > 0, f'snapshot numbers rise: {seq1} {seq2}')
raise SystemExit(report([]))
