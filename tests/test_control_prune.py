"""C113: old .login/.model notes are pruned; a transcript is parsed once per (size, mtime)."""
import os, sys, tempfile, time
import _tmproot  # noqa: F401  T300: its temp folders are removed at exit
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import control_misc as M, state

d = Path(tempfile.mkdtemp())
class FakeC:
    def notes(self, *p): return d.joinpath(*p)
state.C = FakeC()
old, new = d / 'a.model', d / 'b.login'
old.write_text('x'); new.write_text('y')
os.utime(old, (time.time() - 40 * 86400,) * 2)
assert M.prune_notes(every=0) == 1 and not old.exists() and new.exists()
assert M.prune_notes() == 0  # throttled

t = d / 't.jsonl'; t.write_text('{}\n')
calls = []
M.K.transcript = lambda sid: str(t)
M.K.entries = lambda sid, skip_bad=False: iter([])
M.K.control_state = lambda rows: calls.append(1) or {'title': 'T'}
assert M.cached_state('s')['title'] == 'T' and M.cached_state('s') and len(calls) == 1
t.write_text('{}\n{}\n')
M.cached_state('s'); assert len(calls) == 2
print('ok')
