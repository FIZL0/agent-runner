"""T95: serve this worktree's run page over the real run's state, on 127.0.0.1, for a look-only screenshot."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent_runner import state as S, web as W  # noqa: E402

S.init(Path('/home/rycs/repos/agent-runner'))
W.serve('t95look', int(sys.argv[1]), '127.0.0.1')
print('up', flush=True)
time.sleep(int(sys.argv[2]))
