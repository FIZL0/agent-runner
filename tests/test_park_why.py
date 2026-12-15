"""B1171: a failed gate's reason names the failing suite and its first FAIL line."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import park_why

bad = 0
OUT = """== tests/test_a.py
ok: all good
== tests/test_x.py
ok: setup
FAIL: the row has no title
FAIL: second
ok: the real ~/.claude.json gained no trust entry
FAILED or timed out: tests/test_x.py
"""
for got, want in [(park_why.gate_reason(OUT), 'tests/test_x.py: FAIL: the row has no title'),
                  (park_why.gate_reason('== tests/test_y.py\nboom\nFAILED or timed out: tests/test_y.py'), 'tests/test_y.py failed'),
                  (park_why.gate_reason('just one line\nlast'), 'last'), (park_why.gate_reason(''), '')]:
    ok = got == want
    bad += not ok
    print('ok' if ok else 'FAIL', repr(got), '' if ok else f'want {want!r}')
sys.exit(1 if bad else 0)
