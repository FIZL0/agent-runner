"""B1319: slot log headers are indexed once; later calls read only what was appended."""
import os
import sys
import tempfile
import _tmproot  # noqa: F401  T300: its temp folders are removed at exit
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from unittest import mock  # noqa: E402
from agent_runner import slot_headers, watch  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


d = Path(tempfile.mkdtemp())
watch.C = mock.Mock(notes=lambda n='': d / n if n else d)
log = d / 'slot1.log'
with open(log, 'w') as f:
    f.write('=== 2026-01-01T00:00 T1 session aaa x\n')
    f.write(('noise line ' * 20 + '\n') * 20000)
size = log.stat().st_size
counted = []
real_open = open


def counting_open(p, *a, **k):
    fh = real_open(p, *a, **k)
    if str(p).endswith('.log'):
        counted.append(fh)
    return fh


import builtins  # noqa: E402
builtins.open = counting_open
check('first call finds the session', watch.last_session('T1') == (1, 'aaa'))
counted.clear()
before = slot_headers.bytes_read
check('second call still finds it', watch.last_session('T1') == (1, 'aaa'))
check('second call reads no old bytes', slot_headers.bytes_read == before and not counted)
builtins.open = real_open
with open(log, 'a') as f:
    f.write('=== 2026-01-02T00:00 T1 resume aaa x\n=== 2026-01-03T00:00 T2 sess')
before = slot_headers.bytes_read
check('appended resume found', watch.resumes(1, 'aaa') == 1)
check('only appended bytes read', slot_headers.bytes_read - before < 200)
check('half-written line not taken', watch.last_session('T2') is None)
with open(log, 'a') as f:
    f.write('ion bbb x\n')
check('completed line taken', watch.last_session('T2') == (1, 'bbb'))
with open(log, 'w') as f:
    f.write('=== 2026-01-04T00:00 T3 session ccc x\n')
check('truncated log read again', watch.last_session('T3') == (1, 'ccc') and watch.last_session('T1') is None)
from agent_runner import vitals  # noqa: E402
check('slot_session from the index', vitals.slot_session(log, 'T3') == 'ccc')
os.remove(log)
check('removed log gives none', watch.last_session('T3') is None)
sys.exit(1 if fails else 0)
