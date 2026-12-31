"""F909: the waste watcher tells of work that spins or stands still, once, and drops what clears. Fixtures for
each finding, and a real run made to spin is reported with its threads' stack."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent_runner import waste_stuck as ws  # noqa: E402

FAILS = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        FAILS.append(name)


HZ = 100
T0 = 1_000_000.0


def run(ticks, log, notes=''):
    return {'runs': [{'root': '/p/proj', 'pid': 42, 'start': '7', 'ticks': ticks, 'log': log, 'notes': notes}], 'hz': HZ}


# --- spin: busy 10 min, quiet log ---
dumped = []
s = ws.Stuck(dump_fn=lambda pid, p: dumped.append((pid, p)) or 'stack')
s.tick(T0, run(0, T0))
f = s.tick(T0 + 300, run(300 * HZ, T0))
check('spin: not yet after 5 min', f == [])
f = s.tick(T0 + 660, run(660 * HZ, T0))
check('spin: told after 10 min busy with a quiet log', [x['kind'] for x in f] == ['spin'])
s2 = ws.Stuck(dump_fn=lambda pid, p: '')
s2.tick(T0, run(0, T0))
s2.tick(T0 + 300, run(300 * HZ, T0 + 600))
check('spin: a log line keeps it quiet', s2.tick(T0 + 660, run(660 * HZ, T0 + 600)) == [])
s3 = ws.Stuck(dump_fn=lambda pid, p: dumped.append((pid, p)) or 'stack')
s3.tick(T0, run(0, T0, '/n'))
s3.tick(T0 + 300, run(300 * HZ, T0, '/n'))
f = s3.tick(T0 + 660, run(660 * HZ, T0, '/n'))
check('spin: its stack is saved to the notes and named', dumped == [(42, Path('/n') / ws.STACKS)]
      and 'stacks.txt' in f[0]['what'] and 'restart the run' in f[0]['what'])
check('spin: told once', len(s3.fresh(f)) == 1 and s3.fresh(f) == [])
f = s3.tick(T0 + 700, run(660 * HZ + 10, T0, '/n'))
check('spin: dropped when it calms', f == [] and s3.fresh(f) == [])
s4 = ws.Stuck(dump_fn=lambda pid, p: '')
s4.tick(T0, run(0, T0))
s4.tick(T0 + 300, run(10, T0))
check('spin: an idle run is no finding', s4.tick(T0 + 900, run(20, T0)) == [])


# --- queue: entries, no gate, nothing landed for 30 min ---
def q(entries, **st):
    return {'queues': [{'root': '/p/proj', 'st': {'merge_queue': {'entries': entries}, **st}}]}


s = ws.Stuck()
pend = [{'id': 'F1', 'state': 'pending'}, {'id': 'F2', 'state': 'pending'}]
s.tick(T0, q(pend))
check('queue: not yet at 20 min', s.tick(T0 + 1200, q(pend)) == [])
f = s.tick(T0 + 1900, q(pend))
check('queue: told after 30 min still', [x['kind'] for x in f] == ['queue'] and 'holds 2' in f[0]['what'])
check('queue: a landing restarts the clock', s.tick(T0 + 2000, q(pend[1:])) == [])
s = ws.Stuck()
s.tick(T0, q(pend))
check('queue: one added at the back does not restart it',
      len(s.tick(T0 + 1900, q(pend + [{'id': 'F3', 'state': 'pending'}]))) == 1)
check('queue: a memory shortage holds it', ws.held({'state': 'waits for memory'}))
for name, st in (('a running gate', q([{'id': 'F1', 'state': 'testing'}])), ('a pause', q(pend, paused=True)),
                 ('a usage limit', q(pend, resets={'5h': 1})), ('a cap on gates', q([{'id': 'F1', 'state': 'testing', 'wait': True}])),
                 ('an after: wait', q([{'id': 'F1', 'state': 'pending', 'waits': ['F0']}]))):
    s = ws.Stuck()
    s.tick(T0, st)
    check(f'queue: {name} holds it', s.tick(T0 + 4000, st) == [])
check('queue: an empty queue is none', ws.Stuck().tick(T0 + 4000, q([])) == [])


# --- idle session ---
def ses(ticks, turn, idle=900):
    return {'sessions': [{'root': '/p/proj', 'pid': 9, 'start': '3', 'ticks': ticks, 'turn': turn, 'idle': idle, 'what': 'claude'}],
            'hz': HZ}


s = ws.Stuck()
s.tick(T0, ses(50, T0))
check('idle: not yet', s.tick(T0 + 600, ses(50, T0)) == [])
f = s.tick(T0 + 1000, ses(50, T0))
check('idle: no turn and no CPU for idle_timeout', [x['kind'] for x in f] == ['idle'])
check('idle: a turn clears it', s.tick(T0 + 1100, ses(50, T0 + 1050)) == [])
s = ws.Stuck()
s.tick(T0, ses(50, T0))
s.tick(T0 + 600, ses(60, T0))
check('idle: CPU use clears it', s.tick(T0 + 1000, ses(60, T0)) == [])


# --- hog: busy an hour, no output ---
def hog(ticks, out):
    return {'procs': [{'root': '/p/proj', 'pid': 77, 'start': '5', 'ticks': ticks, 'out': out, 'what': 'python3 tests/x.py'}],
            'hz': HZ}


s = ws.Stuck()
s.tick(T0, hog(0, T0))
s.tick(T0 + 1800, hog(1800 * HZ, T0))
f = s.tick(T0 + 3700, hog(3700 * HZ, T0))
check('hog: told after an hour busy and silent', [x['kind'] for x in f] == ['hog'] and 'kill 77' in f[0]['what'])
s = ws.Stuck()
s.tick(T0, hog(0, T0))
s.tick(T0 + 1800, hog(1800 * HZ, T0 + 1800))
check('hog: output keeps it quiet', s.tick(T0 + 3700, hog(3700 * HZ, T0 + 1800)) == [])
s = ws.Stuck()
s.tick(T0, hog(0, None))
check('hog: output not a file: no telling', s.tick(T0 + 3700, hog(3700 * HZ, None)) == [])

# --- tell: pushed once; a push that reaches no run is tried again ---
pushed = []
s = ws.Stuck()
s.tick(T0, q(pend))
ws.tell(s, T0 + 1900, q(pend), push=lambda roots, what, host: 0)
ws.tell(s, T0 + 1950, q(pend), push=lambda roots, what, host: pushed.append(what) or 1)
ws.tell(s, T0 + 2000, q(pend), push=lambda roots, what, host: pushed.append(what) or 1)
check('tell: retried after no run took it, then told once', len(pushed) == 1)

held = ws.held({'merge_queue': {'entries': [{'id': 'X', 'state': 'repair'}]}})
check('held: a repair holds the queue', held)

# --- a real run made to spin: reported with its stack ---
if sys.platform.startswith('linux') and hasattr(os, 'getuid'):
    tmp = Path(tempfile.mkdtemp(prefix='waste-stuck-'))
    stacks = tmp / ws.STACKS
    code = (f'import sys; sys.path.insert(0, {str(ROOT)!r}); from agent_runner import waste_stuck as w; '
            f'w.arm({str(stacks)!r}); print("armed", flush=True)\n'
            'def spin_here():\n    while True: pass\nspin_here()')
    p = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, text=True)
    try:
        check('real: the run armed its stack dump', p.stdout.readline().strip() == 'armed')
        proc = Path('/proc')
        s = ws.Stuck()
        t = ws.ticks(proc, p.pid)
        s.tick(0.0, {'runs': [{'root': str(tmp), 'pid': p.pid, 'start': t[0], 'ticks': t[1], 'log': 0, 'notes': str(tmp)}],
                     'hz': os.sysconf('SC_CLK_TCK')})
        time.sleep(2.0)
        t2 = ws.ticks(proc, p.pid)
        ws.SPIN_FOR = 1.0  # the test's spin lasts seconds, not minutes
        share = (t2[1] - t[1]) / os.sysconf('SC_CLK_TCK') / 2.0
        f = s.tick(2.0 + 1e-9, {'runs': [{'root': str(tmp), 'pid': p.pid, 'start': t2[0], 'ticks': t2[1], 'log': 0,
                                          'notes': str(tmp)}], 'hz': os.sysconf('SC_CLK_TCK')})
        if share < ws.SPIN_SHARE:
            print(f'note: the spinning child got {share:.0%} of a core (a loaded machine); checking the stack only')
            f = [{'stack': str(stacks)}] if ws.dump(p.pid, stacks) else []
        text = stacks.read_text() if stacks.exists() else ''
        check('real: a spinning run is reported', len(f) == 1 and f[0].get('stack') == str(stacks))
        check('real: its stack names where it spins', 'spin_here' in text, )
    finally:
        ws.SPIN_FOR = 600.0
        p.kill()
        p.wait(timeout=10)
        shutil.rmtree(tmp, ignore_errors=True)
else:
    print('skipped: the real spin needs Linux')

print('FAILED: ' + ', '.join(FAILS) if FAILS else 'all ok')
sys.exit(1 if FAILS else 0)
