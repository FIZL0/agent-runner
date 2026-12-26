"""B1241: how long a cold run page snapshot takes to build in a project (the first one a fresh run's events stream sends).
Usage: python3 snaptime.py PROJECT_ROOT"""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.chdir(sys.argv[1])
from agent_runner import state as S  # noqa: E402
from agent_runner.web_snapshot import run_snapshot  # noqa: E402

S.init(Path(sys.argv[1]))
for i in range(2):
    t = time.monotonic()
    s = run_snapshot()
    print(f'snapshot {i}: {time.monotonic() - t:.2f} s, up={s.get("up")}', flush=True)
