"""B887a: a tab in a session's output is drawn with its background (an erase ahead of it), not as a dark box."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import session_frame  # noqa: E402

page = session_frame.with_head(b'<html><head></head><body></body></html>', 'chat-1', 'dark').decode()
fails = []
m = re.search(r'function tabFill\(d\)\{.*?return o\.buffer\}', page, re.S)
if not m:
    fails.append('no tabFill in head')
elif shutil.which('node'):
    js = m.group(0) + '''
function run(s){var b=new TextEncoder().encode('0'+s);return new TextDecoder().decode(new Uint8Array(tabFill(b.buffer)))}
console.log(JSON.stringify([run('ok\\tfalse\\r\\n  out\\t"x"'), run('one line prompt')]))'''
    got = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)
    if got[0] != '0ok\x1b[8X\tfalse\r\n  out\x1b[8X\t"x"':
        fails.append(f'tabs not filled: {got[0]!r}')
    if got[1] != '0one line prompt':
        fails.append(f'a prompt with no tab changed: {got[1]!r}')
if 'if(what===48)e={data:tabFill(e.data)}' not in page:
    fails.append('output not passed through tabFill')
for f in fails:
    print('FAIL', f)
print('ok' if not fails else f'{len(fails)} failed')
sys.exit(1 if fails else 0)
