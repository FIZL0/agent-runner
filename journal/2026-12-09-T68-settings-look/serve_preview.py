"""Serve this worktree's run page on a throwaway repo, passkeys switched on, for screenshots (T68, T69).
python3 journal/2026-12-09-T68-settings-look/serve_preview.py PORT [off]"""
import sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
import _web
repo = _web.fake_repo(Path(tempfile.mkdtemp()))  # before the modules that take state.C at import
from agent_runner import passkey, web, watch_usage, state
watch_usage.C = state.C
passkey.PASSKEYS_ON = len(sys.argv) < 3
srv = web.serve('tok', int(sys.argv[1]), '127.0.0.1')
print('ready', flush=True)
time.sleep(600)
