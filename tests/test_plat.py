"""B1161a: a slot in its own memory-capped systemd scope. A memory hog in one slot scope is killed there;
this process (the run) and another slot go on, and the dead scope reports oom-kill with its peak."""
from __future__ import annotations

import os
import subprocess as sp
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import plat  # noqa: E402

fails = 0


def check(ok, what):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    fails += 0 if ok else 1


# pure parts
check(plat.slot_memory_max(0.5, total=8 << 30) == 4 << 30, 'default cap is a share of RAM')
check(plat.slot_memory_max(0, total=8 << 30) is None, 'share 0 means no cap')
argv = plat.slot_scope('ar-test-x', memory_max=100 << 20, probe=False)
check(argv[:3] == ['systemd-run', '--user', '--scope'] and 'MemoryMax=104857600' in argv
      and 'MemorySwapMax=0' in argv, 'scope argv has MemoryMax and no swap')
check(not any(a.startswith('MemoryHigh=') for a in argv),
      'no MemoryHigh: a stalled hog makes systemd-oomd close other apps (B1174)')
check(plat.oom_reason({'Result': 'oom-kill', 'MemoryPeak': str(300 << 20)}) == 'killed for memory (peak 300 MB)',
      'oom reason names the peak')
check(plat.oom_reason({'Result': 'success'}) is None, 'no reason when not oom')

# live: a REAL kernel OOM kill. Opt-in (T158), so the default gate never raises an OOM notification; the
# simulated checks above and in test_slot_oom.py cover the decisions, not that systemd really kills the hog.
#   AGENT_RUNNER_REAL_OOM=1 python3 tests/test_plat.py
if os.environ.get('AGENT_RUNNER_REAL_OOM') != '1':
    print('skip live scope check: real OOM kill is opt-in (set AGENT_RUNNER_REAL_OOM=1)')
elif not plat.slot_scope('ar-probe-%d' % os.getpid(), memory_max=64 << 20):
    print('skip live scope check: no systemd user manager here')
else:
    pid = os.getpid()
    hog_unit, calm_unit = f'ar-test-hog-{pid}', f'ar-test-calm-{pid}'
    hog = sp.Popen([*plat.slot_scope(hog_unit, memory_max=64 << 20), sys.executable, '-c',
                    'b=[]\nwhile True: b.append(bytearray(8<<20))'], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    calm = sp.Popen([*plat.slot_scope(calm_unit, memory_max=64 << 20), 'sleep', '900'],  # outlives the hog, also on a busy machine
                    stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    try:
        hog.wait(timeout=300)
        res = plat.scope_result(hog_unit)
        check(res.get('Result') == 'oom-kill', f'hog scope Result=oom-kill (got {res})')
        check(bool(plat.oom_reason(res)), 'hog gives an oom reason: %s' % plat.oom_reason(res))
        time.sleep(0.5)
        check(calm.poll() is None, f'the other slot goes on (rc {calm.poll()})')
        check(True, 'the run (this process) goes on')
    finally:
        calm.kill()
        calm.wait()
        plat.scope_result(calm_unit)
sys.exit(1 if fails else 0)
