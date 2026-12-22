"""F823c: screenshots of Settings > Upkeep (the Use spare limit row) at 390 and 1280 px, from this worktree's run page
served on a throwaway repo. Run: python3 journal/2026-12-21-F823c-spare-switch/shots.py
The first settings read is dropped in headless chromium (as B1152 was for Tools), so it clicks Try again first."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from _web import fake_repo  # noqa: E402
from agent_runner import shot, web as W  # noqa: E402

out = Path(__file__).resolve().parent
OVER = shot.OVERFLOW_JS
# before the overflow read: bring the row to the top and say whether it is there
shot.OVERFLOW_JS = ("(function(){var r=[...document.querySelectorAll('.srow')].find(e=>/Use spare limit/.test(e.innerText));"
                    "if(r){r.scrollIntoView({block:'center'})}console.log(!!r)})()," + OVER)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    os.chdir(fake_repo(Path(d)))
    token = W.web_token()
    srv = W.serve(token, 0, '127.0.0.1', snap=lambda: {})
    try:
        url = f'http://127.0.0.1:{srv.server_address[1]}/?t={token}#settings'
        for w in (390, 1280):
            for first in (['--click', '[data-setload]'], [], ['--click', '[data-setload]'], [], []):  # Try again only when the first read was dropped
                if shot.cmd_shot([url, '--width', str(w), '--height', '900', *first,
                                  '--click', '[data-setopen="#advanced"]', '--wait', '.srow',
                                  '--out', str(out / f'upkeep-{w}.png')]) == 0:
                    break
    finally:
        srv.shutdown()
