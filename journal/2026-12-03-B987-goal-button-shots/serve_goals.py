"""B987: serves a run page on a temp project with two open goals (one paused, long titles), for `run shot`.
Usage: python3 serve_goals.py  (prints the URL, serves until killed)."""
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]

from _web import fake_repo  # noqa: E402
from agent_runner import goal, state as S, web as W  # noqa: E402

d = Path(tempfile.mkdtemp())
repo = fake_repo(d)
todo = repo / 'plan' / 'TODO.md'
todo.write_text(todo.read_text() + '- [ ] **F3** A very long task title that goes on and on to check that it never widens the Home page on a phone screen | files: c.py\n')
nd = S.C.notes()
goal.new_goal(nd, 'Make the board page load in under a second on a phone, even with a hundred tasks queued')
goal.mark(nd, 'G1', task='F1')
goal.mark(nd, 'G1', task='F3')
goal.new_goal(nd, 'Second goal, paused')
goal.mark(nd, 'G2', state='paused', task='B2')
srv = W.serve('tok', 0, '127.0.0.1')
print(f'http://127.0.0.1:{srv.server_address[1]}/?t=tok', flush=True)
while True:
    time.sleep(60)
