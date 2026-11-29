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
raise SystemExit(report([]))
