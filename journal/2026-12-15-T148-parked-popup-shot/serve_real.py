"""T148: serve the main checkout's real state with this worktree's code, on 127.0.0.1, for a screenshot.

    python3 journal/2026-12-15-T148-parked-popup-shot/serve_real.py   (prints the URL, serves 10 minutes)
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model, watch_usage, web_snapshot  # noqa: E402,F401
from agent_runner import web as W  # noqa: E402

S.init(Path('/home/rycs/repos/agent-runner'))
watch_usage.C = S.C
token = W.web_token()
srv = W.serve(token, 0, '127.0.0.1')
print(f'http://127.0.0.1:{srv.server_address[1]}/?t={token}', flush=True)
time.sleep(600)
