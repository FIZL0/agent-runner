"""F853: a test file that flakes 3 times in 7 days queues one T task; a 4th flake adds none while it is open."""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import flake_marker as FM  # noqa: E402

fails = 0


def ok(cond, what):
    global fails
    print(('ok   ' if cond else 'FAIL ') + what)
    fails += 0 if cond else 1


with tempfile.TemporaryDirectory() as d:
    p = Path(d) / '.runner' / 'flakes.jsonl'
    added, opened, logs = [], set(), []

    def add(test, text):
        tid = f'T{len(added) + 1}'
        added.append((tid, test, text))
        opened.add(tid)
        return tid

    def run():
        return FM.queue_fixes(p, add, lambda t: t in opened, log=logs.append)

    FM.record(p, 'tests/test_x.py', 'B1')
    FM.record(p, 'tests/test_x.py', 'B2')
    ok(run() == [], 'two flakes queue nothing')
    FM.record(p, 'tests/test_x.py', 'B3')
    ok(run() == ['T1'], 'the third flake queues one task')
    ok('tests/test_x.py' in added[0][2] and 'B3' in added[0][2], 'the task names the file and the flaky gates')
    ok(any('T1' in ln for ln in logs), 'a line is left in the run log')
    FM.record(p, 'tests/test_x.py', 'B4')
    ok(run() == [] and len(added) == 1, 'a fourth flake adds none while the task is open')
    opened.discard('T1')
    ok(run() == ['T2'], 'once that task is done, flaking again queues a new one')
    old = Path(d) / 'old.jsonl'
    for t in ('a', 'b', 'c'):
        FM.record(old, 'tests/test_y.py', t)
    ok(FM.repeat_flakes(old, now=time.time() + 8 * 86400) == {}, 'flakes older than 7 days do not count')

# B1305: a name wholly in quotes or backticks is taken as it is, however many words; prose is still refused
from agent_runner.merge import flake_names  # noqa: E402
ok(flake_names('"make -C native package"') == ['make -C native package'], 'a quoted 4-word name is kept')
ok(flake_names('`make -C native package`') == ['make -C native package'], 'a backticked 4-word name is kept')
ok(flake_names('I could not tell which test failed here') == [], 'prose is still refused')
ok(flake_names('tests/test_a.py, "make -C native package"') == ['tests/test_a.py', 'make -C native package'],
   'a list keeps both names')

sys.exit(1 if fails else 0)
