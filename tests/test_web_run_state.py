"""B1241: after a stop and a start, the run page shows the new run as up within seconds: a refresh does not draw the
last page's 'Not up' from the kept snapshot, and a fresh run's events stream says whether it is up before its first full
snapshot is built (which takes long while merges load the machine)."""
from __future__ import annotations

import sys
import threading
import time
import urllib.request
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from _check import check, eq, report  # noqa: E402
from _web import fake_repo, in_tmp, logic_js  # noqa: E402

from agent_runner import plat  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402


def test_kept_snapshot():
    down = {'up': False, 'run': {'state': 'Not up', 'say': 'Not up', 'tone': ''}, 'status': ['no run is up'], 'queue': []}
    got = logic_js([['snapKept', down], ['runPill', {'status': [], 'queue': []}]])
    kept = got[0] or {}
    check('up' not in kept and 'run' not in kept, "a kept snapshot leaves out whether the run was up: it may be old", kept)
    eq(got[1], {'text': '', 'cls': ''}, 'with no live snapshot yet the state pill says nothing, not Not up')
    eq(kept.get('status'), ['no run is up'], 'the rest of the kept snapshot still draws at once')


def first_event(url: str, wait: float) -> tuple[float, str]:
    """(seconds until the events stream's first snapshot line, that line)."""
    t = time.monotonic()
    with urllib.request.urlopen(url, timeout=wait) as r:
        for raw in r:
            line = raw.decode('utf-8')
            if line.startswith('data: '):
                return time.monotonic() - t, line[6:].strip()
    return wait, ''


@in_tmp
def test_glance_first(tmp: Path):
    fake_repo(tmp)
    lock = plat.lock(S.C.notes('run.lock'))  # a run is up here
    real, slow = U.snapshot, threading.Event()

    def heavy(*a, **k):
        slow.wait(8)  # the first full snapshot of a run that starts beside many merges
        return real(*a, **k)
    srv = None
    try:
        with mock.patch.object(U, 'snapshot', heavy):
            srv = W.serve('tok', 0, '127.0.0.1')
            port = srv.server_address[1]
            secs, line = first_event(f'http://127.0.0.1:{port}/events?t=tok', 20)
            slow.set()
        check(secs < 3, 'the events stream says something within seconds, before the full snapshot is built', f'{secs:.1f} s')
        check('"up": true' in line, 'what it says first is that the run is up', line[:200])
    finally:
        slow.set()
        if srv:
            srv.stop()
        if lock:
            lock.close()


if __name__ == '__main__':
    raise SystemExit(report([test_kept_snapshot, test_glance_first]))
