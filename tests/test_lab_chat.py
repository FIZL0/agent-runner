"""F704b: the lab chat: a tap goes into the chat with the element and the width; the agent's edit reloads the page;
Keep it files a task."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))

from _check import check, eq, report  # noqa: E402

import lab_chat as LC  # noqa: E402


def get(url: str) -> str:
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.read().decode('utf-8')


def post(url: str, body: dict) -> dict:
    req = urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


eq(LC.tap_line({'path': 'nav > button.on', 'text': ' Needs\n you ', 'rect': {'x': 1, 'y': 2, 'w': 30, 'h': 20},
                'width': 390}),
   'Tapped nav > button.on "Needs you" at 1,2 30x20, page width 390px', 'a tap line says where and the width')

tmp = Path(tempfile.mkdtemp(prefix='lab-chat-'))
wt = tmp / 'wt'
shutil.copytree(LC.ROOT / 'agent_runner' / 'page', wt / 'agent_runner' / 'page')
shutil.copy(LC.ROOT / 'agent_runner' / 'web_page.html', wt / 'agent_runner' / 'web_page.html')
for c in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'base']):
    subprocess.run(['git', *c], cwd=wt, check=True, capture_output=True)
subprocess.run(['git', 'config', 'user.name', 't'], cwd=wt, check=True)
subprocess.run(['git', 'config', 'user.email', 't@t'], cwd=wt, check=True)
css = sorted((wt / 'agent_runner' / 'page').glob('*.css'))[0]
agent = [sys.executable, '-c', f'import sys; open({str(css)!r}, "a").write("\\n/* lab */\\n"); print("made it blue")']
plan = [sys.executable, '-c', 'import sys; print("Added F999:", " ".join(sys.argv[1:]))']
chat = LC.Chat(worktree=wt, agent=agent, plan=plan)
chat.branch = 'lab/test'

srv, lab, chat = LC.serve(port=0, chat=chat)
try:
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    page = get(f'{base}/lab/chat')
    for bit in ('id="f"', 'id="chat"', 'Keep it', '/lab/chat/tap', 'data-w="phone"', 'id="chatb"', 'id="mic"',
                'SpeechRecognition', '--accent:', 'data-theme="dark"'):
        check(bit in page, f'the chat page has {bit}')
    check('width:340px' not in page, 'no fixed 340px aside')
    check('__' not in page.split('<script>')[-1].split('</script>')[0].replace('__proto__', ''), 'no placeholder left')
    said = post(f'{base}/lab/chat/tap', {'label': 'Phone layout of Needs you', 'path': 'main > section#needs > h2',
                                         'text': 'Needs you',
                                         'rect': {'x': 0, 'y': 40, 'w': 390, 'h': 24}, 'width': 390})
    check('section#needs > h2' in said['line'] and '390px' in said['line'], 'the tap answers with element + width')
    lines = json.loads(get(f'{base}/lab/chat/lines'))
    eq(lines[-1]['who'], 'tap', 'the tap is in the chat')
    eq(lines[-1]['text'], 'Tapped: Phone layout of Needs you', 'in words, no selector or box')
    check('width 390' in lines[-1]['detail'], 'the detail keeps where it is and the width')
    check('section#needs > h2' in chat.prompt('x'), "the agent's prompt carries the tapped element")
    first = get(f'{base}/lab/print')
    chat.say('make the heading blue', wait=True)
    eq(chat.lines[-1], {**chat.lines[-1], 'who': 'agent', 'text': 'made it blue'}, "the agent's answer is in the chat")
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and get(f'{base}/lab/print') == first:
        time.sleep(0.1)
    check(get(f'{base}/lab/print') != first, "the agent's edit in the lab worktree reloads the page")
    check('/* lab */' in get(f'{base}/?t={LC.L.TOKEN}'), "the page served is the lab worktree's")
    kept = post(f'{base}/lab/chat/keep', {})
    check(kept['ok'], 'Keep it files a task')
    check(kept['said'].startswith('Added F999') and 'make the heading blue' in kept['said'], 'named by the ask')
    check('--files agent_runner/page/' + css.name in kept['said'], 'with the changed page file')
    check(Path(kept['patch']).is_file() and '/* lab */' in Path(kept['patch']).read_text(), 'and its patch saved')
    eq(chat.changed(), [], 'the change is committed on the lab branch')
    Path(kept['patch']).unlink()
    eq(post(f'{base}/lab/chat/keep', {})['ok'], False, 'nothing left to keep')
    # B1160: plan add refuses a near-duplicate; Keep offers two buttons, never a command
    log = tmp / 'plan.log'
    chat.plan = [sys.executable, '-c',
                 'import sys\n'
                 f'open({str(log)!r}, "a").write(" ".join(sys.argv[1:]) + "\\n")\n'
                 'if "--force" in sys.argv: print("Added F1000"); sys.exit(0)\n'
                 'sys.stderr.write("./run plan: not added: already open, and may be the same work:\\n'
                 '  F804: Lab page tweak\\n`./run plan note <ID> TEXT` it there; if it is different work, '
                 'add it again with --force\\n"); sys.exit(3)']
    chat.note = [sys.executable, '-c',
                 f'import sys; open({str(log)!r}, "a").write("NOTE " + " ".join(sys.argv[1:]) + "\\n"); '
                 'print("noted on " + sys.argv[1])']
    with open(css, 'a') as f:
        f.write('/* lab 2 */\n')
    dup = post(f'{base}/lab/chat/keep', {})
    eq(dup['ok'], False, 'a near-duplicate is not filed yet')
    last = json.loads(get(f'{base}/lab/chat/lines'))[-1]
    check('./run' not in last['text'] and '--force' not in last['text'] and 'note <ID>' not in last['text'],
          'the chat shows no command')
    eq([c['label'] for c in last.get('choices', [])], ['Add to F804 as a note', 'File as new task'],
       'two buttons are offered')
    check('choices' in page or 'choices' in get(f'{base}/lab/chat'), 'the page draws the buttons')
    noted = post(f'{base}/lab/chat/keep', last['choices'][0]['body'])
    check(noted['ok'] and 'NOTE F804' in log.read_text(), 'Add as a note runs plan note on F804')
    check(Path(noted['patch']).name in log.read_text().split('NOTE')[-1], 'the note names the patch')
    with open(css, 'a') as f:
        f.write('/* lab 3 */\n')
    post(f'{base}/lab/chat/keep', {})
    last = json.loads(get(f'{base}/lab/chat/lines'))[-1]
    new = post(f'{base}/lab/chat/keep', last['choices'][1]['body'])
    check(new['ok'] and '--force' in log.read_text().splitlines()[-1], 'File as new task adds with --force')
    eq(post(f'{base}/lab/chat/keep', last['choices'][1]['body'])['ok'], False, 'a choice works once')
finally:
    srv.stop()
    shutil.rmtree(tmp, ignore_errors=True)
sys.exit(report([]))
