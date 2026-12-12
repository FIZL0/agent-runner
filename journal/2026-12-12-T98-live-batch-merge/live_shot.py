"""T98: draw the Status view's Finishing up list from the live run's merging rows, with this branch's code.

    cd /home/rycs/repos/agent-runner && python3 <worktree>/journal/2026-12-12-T98-live-batch-merge/live_shot.py <worktree> OUT.html
Then: run shot OUT.html --width 390 / 1280.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

wt = Path(sys.argv[1])
sys.path[:0] = [str(wt), str(wt / 'tests')]
from agent_runner import merge_rows as M  # noqa: E402
from agent_runner import state as S  # noqa: E402

S.share(C=S.cfg(Path.cwd()))  # read only; not S.init()
st = json.loads(Path('.runner/STATE').read_text(encoding='utf-8'))
rows = M.rows(st, {}, lambda sid: '', {})
import test_web_status_view as T  # noqa: E402
from agent_runner import web as W  # noqa: E402

snap = {**T.BATCH, 'merging': rows}
tmp = Path(tempfile.mkdtemp())
logic = (W.PAGE_DIR / '032-status.logic.js').read_text(encoding='utf-8')
status = (W.PAGE_DIR / '076-status.js').read_text(encoding='utf-8')
(tmp / 'driver.js').write_text(T.DRIVER.replace('BATCH', json.dumps(snap)).replace('LOGIC', json.dumps(logic)).replace('STATUS', json.dumps(status)), encoding='utf-8')
(tmp / 'snap.json').write_text(json.dumps(T.BATCH), encoding='utf-8')
r = subprocess.run(['node', str(tmp / 'driver.js'), str(W.PAGE), str(tmp / 'snap.json')], capture_output=True, text=True, timeout=60)
body = json.loads(r.stdout)['batch']
css = ''.join(re.findall(r'<style[^>]*>.*?</style>', W.page_html().decode(), re.S))
Path(sys.argv[2]).write_text(f'<!doctype html><meta name=viewport content="width=device-width">{css}<body><main style="padding:12px">{body}</main>', encoding='utf-8')
