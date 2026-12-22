"""B1197: the projects list Runner Home keeps (localStorage, one per origin) is not shared with the lab's page,
served on the same origin under /lab/x/: its example projects never show on the real overview."""
import json
import re
import subprocess
import sys
from pathlib import Path

src = (Path(__file__).resolve().parent.parent / 'agent_runner' / 'page' / '050-home.js').read_text(encoding='utf-8')
line = re.search(r'^const PCACHE=.*$', src, re.M).group(0)


def key(path: str) -> str:
    js = f'const location={{pathname:{json.dumps(path)}}};{line}\nconsole.log(PCACHE)'
    return subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout.strip()


real = {key('/'), key('/p/agent-runner/'), key('/p/x/lab/')}
lab = {key('/lab/x/'), key('/p/agent-runner/lab/x/'), key('/p/agent-runner/lab/x/p/busy/')}
fails = []
if len(real) != 1:
    fails.append(f'the real pages keep different lists: {real}')
if real & lab:
    fails.append(f'the lab page keeps its projects under the real key: {real & lab}')
print('FAIL: ' + '; '.join(fails) if fails else 'ok: the lab keeps its own projects list')
sys.exit(1 if fails else 0)
