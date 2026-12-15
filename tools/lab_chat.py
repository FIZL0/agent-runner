#!/usr/bin/env python3
"""F704b: the lab chat. The lab (tools/lab.py) with a chat sidebar over the page (F752: opened by its button).

    python3 tools/lab_chat.py [--port N] [--fixture PATH]    open the printed /lab/chat URL

- Tap: switch on "tap", tap an element on the page, and it goes into the chat with where it is (a selector path,
  its text, its box) and the page width.
- Say: what you write (with the tapped elements) goes to an agent (`claude -p`) working in a lab worktree of its own
  (a git worktree on a lab/* branch); the lab serves that worktree's agent_runner/page, so the page reloads when the
  agent edits it.
- Keep it: commits the change on the lab branch, saves it as a patch under .runner/lab/, and files a task
  (`agent-runner plan add F ...`) that applies it, so the runner tests and merges it like any task.
A dev tool: no cli.py command, not in the package."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lab as L  # noqa: E402

W = L.W
web_urls = L.web_urls
ROOT = L.ROOT
AGENT = ['claude', '-p', '--permission-mode', 'acceptEdits']  # the agent; the prompt goes last
PLAN = [str(ROOT / 'run'), 'plan', 'add', 'F']  # files a task: text, then --files
NOTE = [str(ROOT / 'run'), 'plan', 'note']  # B1160: adds a note to a task: ID, then text


def same_work(said: str) -> list[str]:
    """The open task ids plan add named when it refused the text as maybe the same work, best first."""
    import re
    if 'may be the same work' not in said and 'is this task, word for word' not in said:
        return []
    ids = re.findall(r'^\s+([A-Z]+\d+[a-z]*):', said, re.M)
    return ids or re.findall(r'not added: ([A-Z]+\d+[a-z]*) is this task', said)


def tap_line(t: dict) -> str:
    """One chat line for a tapped element: where it is and the width."""
    text = ' '.join(str(t.get('text', '')).split())[:80]
    r = t.get('rect') or {}
    box = f"{r.get('x', 0)},{r.get('y', 0)} {r.get('w', 0)}x{r.get('h', 0)}"
    return (f"Tapped {t.get('path', '?')}" + (f' "{text}"' if text else '') +
            f" at {box}, page width {t.get('width', '?')}px")


def tap_said(t: dict) -> str:
    """The chat's line for a tap: in words ('Tapped: Phone layout of Needs you'), no selector or box."""
    said = ' '.join(str(t.get('label') or t.get('text') or '').split())[:120]
    return 'Tapped: ' + (said or f"an element, page width {t.get('width', '?')}px")


class Chat:
    """The chat's lines, its lab worktree, the agent, and Keep it."""

    def __init__(self, worktree: Path | None = None, agent=None, plan=None):
        self.lines: list[dict] = []
        self.taps: list[str] = []
        self.lock = threading.Lock()
        self.busy = False
        self.waiting: list[str] = []
        self.agent = agent if agent is not None else AGENT
        self.plan = plan if plan is not None else PLAN
        self.note = NOTE
        self.held: dict | None = None  # B1160: a kept change plan add refused as a near-duplicate, waiting on a button
        self.worktree = worktree
        self.branch = ''

    def add(self, who: str, text: str) -> None:
        with self.lock:
            self.lines.append({'who': who, 'text': text, 'at': int(time.time())})

    def tap(self, t: dict) -> str:
        line = tap_line(t)
        self.taps.append(line)
        with self.lock:  # F752: the chat shows what was tapped in words; the selector and box go to the agent only
            self.lines.append({'who': 'tap', 'text': tap_said(t), 'detail': line, 'at': int(time.time())})
        return line

    def make_worktree(self) -> Path:
        """A git worktree on a new lab/* branch, made once, from this checkout's HEAD."""
        if self.worktree is None:
            self.branch = 'lab/' + time.strftime('%Y%m%d-%H%M%S')
            at = ROOT / '.runner' / 'lab' / self.branch.replace('/', '-')
            subprocess.run(['git', '-C', str(ROOT), 'worktree', 'add', '-b', self.branch, str(at)],
                           check=True, capture_output=True)
            self.worktree = at
        point(self.worktree)
        return self.worktree

    def prompt(self, said: str, taps: list[str] | None = None) -> str:
        where = '\n'.join(self.taps if taps is None else taps) or '(nothing tapped)'
        return ('You edit the agent_runner run page in this checkout: only files under agent_runner/page/ and '
                'agent_runner/web_page.html. Read docs/STYLE.md and the docs/style file for the area first. '
                f'The person looked at these elements:\n{where}\n\nThey ask: {said}\n'
                'Make the change, then say in one or two lines what you changed.')

    def say(self, said: str, wait: bool = False) -> None:
        self.add('person', said)
        with self.lock:
            self.waiting.append(said)
            if self.busy:
                self.lines.append({'who': 'lab', 'text': 'The agent is still at work; this goes with the next turn.',
                                   'at': int(time.time())})
                return
            self.busy = True

        def go() -> None:
            while True:
                with self.lock:  # every message and tap so far goes in this turn; later ones in the next
                    asks, taps = self.waiting[:], self.taps[:]
                    self.waiting.clear()
                    del self.taps[:len(taps)]
                    if not asks:
                        self.busy = False
                        return
                try:
                    wt = self.make_worktree()
                    r = subprocess.run(self.agent + [self.prompt('\n'.join(asks), taps)], cwd=wt,
                                       capture_output=True, text=True, timeout=1800)
                    self.add('agent', (r.stdout or r.stderr or '(no answer)').strip())
                except Exception as e:  # shown in the chat, the lab goes on
                    self.add('lab', f'The agent did not run: {e}')

        t = threading.Thread(target=go, name='lab-agent', daemon=True)
        t.start()
        if wait:
            t.join()

    def changed(self) -> list[str]:
        """The page files the lab changed, staged, one path each (new folders and renames as their files)."""
        if self.worktree is None:
            return []
        subprocess.run(['git', 'add', '-A', '--', 'agent_runner'], cwd=self.worktree, capture_output=True)
        out = subprocess.run(['git', 'diff', '--cached', '--name-only', '--no-renames'], cwd=self.worktree,
                             capture_output=True, text=True).stdout
        return [ln.strip() for ln in out.splitlines() if ln.strip()]

    def keep(self, title: str = '', how: str = '', task: str = '') -> dict:
        """Keep it: commit the lab change, save its patch, file a task that applies it. B1160: when plan add
        refuses it as maybe the same work as an open task, the chat offers two buttons (`how`): 'note' adds it to
        that task as a note, 'new' files it anyway (--force)."""
        if how:
            return self.keep_held(how, task)
        files = self.changed()
        if not files:
            self.add('lab', 'Nothing to keep: the page files are unchanged.')
            return {'ok': False, 'files': []}
        wt = self.worktree
        said = [ln['text'] for ln in self.lines if ln['who'] == 'person']
        title = title or (said[-1] if said else 'a page change made in the lab')
        subprocess.run(['git', 'add', '--', *files], cwd=wt, check=True, capture_output=True)
        subprocess.run(['git', 'commit', '-q', '-m', f'lab: {title}'], cwd=wt, check=True, capture_output=True)
        patch = subprocess.run(['git', 'format-patch', '-1', '--stdout'], cwd=wt, capture_output=True,
                               text=True, check=True).stdout
        out = ROOT / '.runner' / 'lab' / f"keep-{time.strftime('%Y%m%d-%H%M%S')}.patch"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(patch, encoding='utf-8')
        text = (f'Lab change: {title}. Apply the patch {out} (made in the lab chat, branch {self.branch or "lab"}) '
                f'with git apply, look at it in the lab at phone and wide width, and keep the page tests passing.')
        r = subprocess.run(self.plan + [text, '--files', ','.join(files), '--pri', 'normal'], cwd=ROOT,
                           capture_output=True, text=True)
        said_back = (r.stdout or r.stderr).strip()
        got = {'ok': r.returncode == 0, 'files': files, 'patch': str(out), 'said': said_back}
        twins = same_work(said_back) if r.returncode else []
        if twins:
            self.held = {**got, 'text': text, 'twin': twins[0]}
            choices = [{'label': f'Add to {twins[0]} as a note', 'body': {'how': 'note', 'task': twins[0]}}]
            if 'word for word' not in said_back:  # plan add never adds a word-for-word twin, even with --force
                choices.append({'label': 'File as new task', 'body': {'how': 'new'}})
            with self.lock:
                self.lines.append({'who': 'lab', 'at': int(time.time()), 'choices': choices,
                                   'text': f'This change looks like the open task {", ".join(twins)}. '
                                           f'Add it there as a note, or file it as a new task?'})
            return {**got, 'choices': choices}
        self.add('lab', f'Kept: {said_back}' if r.returncode == 0 else f'Filing the task failed: {said_back}')
        return got

    def keep_held(self, how: str, task: str = '') -> dict:
        """B1160: the person's button on a kept change plan add held back as maybe the same work."""
        h, self.held = self.held, None
        if not h:
            self.add('lab', 'Nothing waiting to be filed.')
            return {'ok': False, 'files': []}
        if how == 'note':
            r = subprocess.run(self.note + [task or h['twin'], h['text']], cwd=ROOT, capture_output=True, text=True)
            ok_said, bad = f'Added to {task or h["twin"]} as a note.', 'Adding the note failed'
        else:
            r = subprocess.run(self.plan + [h['text'], '--files', ','.join(h['files']), '--pri', 'normal',
                                            '--force'], cwd=ROOT, capture_output=True, text=True)
            ok_said, bad = '', 'Filing the task failed'
        said_back = (r.stdout or r.stderr).strip()
        self.add('lab', (ok_said or f'Kept: {said_back}') if r.returncode == 0 else f'{bad}: {said_back}')
        return {'ok': r.returncode == 0, 'files': h['files'], 'patch': h['patch'], 'said': said_back}


def point(wt: Path) -> None:
    """Serve the page from this checkout (a lab worktree): the lab sees its files and reloads."""
    pkg = wt / 'agent_runner'
    W.PAGE_DIR = pkg / 'page'
    W.PAGE = W.PageFile(pkg / 'web_page.html', pkg / 'page')
    L.W.PAGE_DIR = W.PAGE_DIR
    web_urls.PAGE_DIR, web_urls.PAGE = W.PAGE_DIR, W.PAGE


MIC = ('<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/>'
       '<path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/></svg>')  # the run page's I.talk
TALK = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg>')

# F752: a sidebar over the lab, in the run page's tokens (dark by default), opened and closed by the Chat button;
# closed at first on a narrow window. Its composer is the control chat's: one rounded box, a mic, Send.
CHAT = """<button type="button" id="chatb" class="fab" aria-label="Lab chat" title="Lab chat"
 aria-controls="chat" aria-expanded="false">__TALK__</button>
<aside id="chat" aria-label="Lab chat"><header><b>Lab chat</b><span id="busy"></span>
 <button type="button" id="keep" class="btn">Keep it</button>
 <button type="button" id="chatx" class="icon" aria-label="Close" title="Close">✕</button></header>
 <div id="lines" role="log"></div><form id="say"><div class="box"><textarea id="text" rows="2"
 placeholder="Ask for a change"></textarea><div class="row"><button type="button" id="tapb" class="btn"
 aria-pressed="false" title="Then tap a part of the page">Tap</button><span class="sp"></span>
 <button type="button" id="mic" class="mic" aria-label="Dictate" title="Dictate">__MIC__</button>
 <button class="send">Send</button></div></div></form></aside>
<style>__TOKENS__
#chat,#chatb{font-family:var(--sans);font-size:var(--fs-n);color:var(--fg)}
body>div#lab{flex:1;display:flex;flex-direction:column;min-height:0;min-width:0}
#chat svg,#chatb svg{width:20px;height:20px;flex:none;stroke:currentColor;fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.fab{position:fixed;right:var(--s4);bottom:var(--s4);z-index:20;width:var(--tap);height:var(--tap);border-radius:50%;
 border:0;background:var(--accent);color:var(--onaccent);display:grid;place-items:center;cursor:pointer;
 box-shadow:0 2px 14px var(--shadow)}
#chat{position:fixed;top:0;right:0;bottom:0;z-index:30;width:min(380px,100vw);display:flex;flex-direction:column;
 background:var(--side);border-left:1px solid var(--line);box-shadow:0 0 24px var(--shadow);
 transform:translateX(105%);visibility:hidden;transition:transform var(--dur-slow) var(--ease),visibility 0s var(--dur-slow)}
body.chat #chat{transform:none;visibility:visible;transition:transform var(--dur-slow) var(--ease)} body.chat .fab{display:none}
body{overflow-x:hidden}
#chat header{display:flex;align-items:center;gap:var(--s2);padding:var(--s2) var(--s3);border-bottom:1px solid var(--line)}
#chat header b{font-family:var(--serif);font-size:var(--fs-l);font-weight:600;flex:1}
#busy{color:var(--muted);font-size:var(--fs-s)}
#chat .btn{font:inherit;font-size:var(--fs-m);min-height:36px;padding:0 var(--s3);border-radius:var(--r-full);
 border:1px solid var(--line2);background:var(--surface);color:var(--fg);cursor:pointer}
#chat .btn[aria-pressed="true"]{border-color:var(--accent);color:var(--accent)}
#chat .icon{width:36px;height:36px;border:0;border-radius:var(--r-s);background:none;color:var(--muted);cursor:pointer;font:inherit}
#lines{flex:1;overflow:auto;padding:var(--s3);display:flex;flex-direction:column;gap:var(--s2)}
#lines p{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.45}
#lines .person{align-self:flex-end;max-width:85%;background:var(--bubble);padding:var(--s2) var(--s3);border-radius:var(--r-l)}
#lines .agent{font-family:var(--serif);font-size:var(--fs-b)}
#lines .tap,#lines .lab{color:var(--muted);font-size:var(--fs-s)}
#lines .choices{display:flex;flex-wrap:wrap;gap:var(--s2);margin-top:var(--s2)}
#say{padding:var(--s2) var(--s3) var(--s3)}
#say .box{background:var(--surface);border:1px solid var(--line2);border-radius:var(--r-xl);padding:var(--s2) var(--s3)}
#say textarea{width:100%;border:0;background:none;color:var(--fg);font:inherit;font-size:var(--fs-b);resize:none;outline:none}
#say textarea::placeholder{color:var(--faint)}
#say .row{display:flex;align-items:center;gap:var(--s2)} #say .sp{flex:1}
#mic{width:36px;height:36px;border-radius:50%;border:0;display:grid;place-items:center;cursor:pointer;
 background:var(--accent);color:var(--onaccent)}
#mic.on{background:var(--bad);color:var(--onbad)} #mic:disabled{background:var(--line2);color:var(--muted);cursor:default}
#say .send{font:inherit;font-size:var(--fs-m);min-height:36px;padding:0 var(--s4);border-radius:var(--r-full);border:0;
 background:var(--fg);color:var(--bg);cursor:pointer}
@media (min-width:760px){body.chat>div#lab{margin-right:min(380px,100vw)}}
</style><script>
let tapping=false;const fr=document.getElementById('f');
const LW=__WIDTHS__;
function open_(on){document.body.classList.toggle('chat',on);localStorage.labChat=on?'1':'0';
 document.getElementById('chatb').setAttribute('aria-expanded',String(on));}
open_(location.hash==='#chat'||(localStorage.labChat?localStorage.labChat==='1':innerWidth>=760));
document.getElementById('chatb').onclick=()=>open_(true);
document.getElementById('chatx').onclick=()=>open_(false);
function label(e){const own=(e.getAttribute('aria-label')||e.innerText||e.getAttribute('title')||'').trim().split('\\n')[0].slice(0,60);
 let h='';for(let n=e;n&&n.nodeType===1;n=n.parentElement){const x=n.querySelector&&n.querySelector(':scope>h1,:scope>h2,:scope>h3');
  if(x&&x!==e){h=x.innerText.trim().split('\\n')[0].slice(0,40);break;}}
 const w=fr.contentWindow.innerWidth,k=Object.keys(LW).find(k=>LW[k]===w);
 const wn=k?k[0].toUpperCase()+k.slice(1)+' layout':w+'px wide';
 return wn+' of '+(own&&h&&own!==h?own+' in '+h:own||h||e.tagName.toLowerCase());}
function post(u,b){return fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});}
function where(e){const p=[];for(let n=e;n&&n.nodeType===1&&n.tagName!=='BODY';n=n.parentElement){
 let s=n.tagName.toLowerCase();if(n.id){p.unshift(s+'#'+n.id);break;}
 const c=[...n.classList].slice(0,2);if(c.length)s+='.'+c.join('.');p.unshift(s);}return p.join(' > ');}
function hook(){const d=fr.contentDocument;if(!d)return;d.addEventListener('click',ev=>{if(!tapping)return;
 ev.preventDefault();ev.stopPropagation();const e=ev.target,r=e.getBoundingClientRect();
 post('/lab/chat/tap',{label:label(e),path:where(e),text:(e.innerText||'').slice(0,200),
  rect:{x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)},
  width:fr.contentWindow.innerWidth});tapping=false;tb.setAttribute('aria-pressed','false');
 if(innerWidth<760)open_(true);},true);}
fr.addEventListener('load',hook);hook();
const tb=document.getElementById('tapb');tb.onclick=()=>{tapping=!tapping;tb.setAttribute('aria-pressed',String(tapping));
 if(tapping&&innerWidth<760)open_(false);};
const SR=window.SpeechRecognition||window.webkitSpeechRecognition,mic=document.getElementById('mic');let rec=null;
if(!SR){mic.disabled=true;mic.title='Dictation needs a browser with speech recognition (Chrome, Safari)';}
mic.onclick=()=>{if(rec){rec.stop();return;}const t=document.getElementById('text'),was=t.value?t.value.replace(/\\s*$/,' '):'';
 rec=new SR();rec.continuous=true;rec.interimResults=true;rec.lang=navigator.language||'en-US';
 rec.onresult=ev=>{let s='';for(const r of ev.results)s+=r[0].transcript;t.value=was+s;};
 rec.onend=()=>{rec=null;mic.classList.remove('on');mic.setAttribute('aria-label','Dictate');};
 rec.onerror=ev=>{t.placeholder='The mic did not start: '+ev.error;};
 try{rec.start();mic.classList.add('on');mic.setAttribute('aria-label','Stop dictating');}catch(e){rec=null;}};
document.getElementById('say').onsubmit=ev=>{ev.preventDefault();const t=document.getElementById('text');
 if(rec)rec.stop();if(t.value.trim())post('/lab/chat/say',{text:t.value});t.value='';};
document.getElementById('text').onkeydown=ev=>{if(ev.key==='Enter'&&!ev.shiftKey&&innerWidth>=760){ev.preventDefault();
 document.getElementById('say').requestSubmit();}};
document.getElementById('keep').onclick=()=>post('/lab/chat/keep',{});
let n=-1;async function lines(){try{const l=await (await fetch('/lab/chat/lines')).json();if(l.length!==n){n=l.length;
 const box=document.getElementById('lines');box.replaceChildren(...l.map(x=>{const p=document.createElement('p');
 p.className=x.who;p.textContent=(x.who==='person'?'You: ':x.who==='agent'?'Agent: ':'')+x.text;
 if(x.choices&&x===l[l.length-1]){const r=document.createElement('span');r.className='choices';
  for(const c of x.choices){const b=document.createElement('button');b.type='button';b.className='btn';
   b.textContent=c.label;b.onclick=()=>{r.remove();post('/lab/chat/keep',c.body);};r.append(b);}p.append(r);}
 return p;}));
 box.scrollTop=box.scrollHeight;}}catch(e){}setTimeout(lines,700);}lines();
</script>"""


def chat_html() -> str:
    page = L.frame_html()
    page = page.replace('<body><nav>', '<body><div id="lab"><nav>', 1)
    page = page.replace('</main><script>', '</main></div><script>', 1)
    chat = (CHAT.replace('__TOKENS__', tokens()).replace('__MIC__', MIC).replace('__TALK__', TALK)
            .replace('__WIDTHS__', json.dumps(L.WIDTHS)))
    page = page.replace('<html>', '<html data-theme="dark">', 1)
    return page.replace('</body>', chat + '</body>', 1)


def tokens() -> str:
    """The run page's colour, font and size tokens (010-shared.css up to its first rule), so the chat wears them."""
    try:
        css = (W.PAGE_DIR / '010-shared.css').read_text(encoding='utf-8')
    except OSError:
        return ''
    end = css.find('*{box-sizing')
    return css[:end] if end > 0 else ''


def serve(fixture: Path = L.FIXTURE, port: int = 0, bind: str = '127.0.0.1', chat: Chat | None = None):
    """Start the lab with its chat; returns (server, lab, chat)."""
    chat = chat or Chat()
    if chat.worktree is not None:
        point(chat.worktree)
    L.page_print = lambda: _print()
    srv, lab = L.serve(fixture, port, bind)
    get = W.Handler.do_GET
    post = W.Handler.do_POST

    def do_get(self) -> None:
        path = urlsplit(self.path).path
        if path == '/lab/chat':
            return self.send(200, chat_html(), 'text/html; charset=utf-8')
        if path == '/lab/chat/lines':
            with chat.lock:
                return self.send(200, json.dumps(chat.lines))
        return get(self)

    def do_post(self) -> None:
        path = urlsplit(self.path).path
        if not path.startswith('/lab/chat/'):
            return post(self)
        n = int(self.headers.get('Content-Length') or 0)
        try:
            body = json.loads(self.rfile.read(n) or b'{}')
        except ValueError:
            return self.send(400, '{"error": "not JSON"}')
        if path == '/lab/chat/tap':
            return self.send(200, json.dumps({'line': chat.tap(body)}))
        if path == '/lab/chat/say':
            chat.say(str(body.get('text', '')))
            return self.send(200, '{"ok": true}')
        if path == '/lab/chat/keep':
            return self.send(200, json.dumps(chat.keep(str(body.get('title', '')), str(body.get('how', '')),
                                                       str(body.get('task', '')))))
        return self.send(404, '{"error": "no such lab route"}')

    W.Handler.do_GET = do_get
    W.Handler.do_POST = do_post
    return srv, lab, chat


def _print() -> str:
    import hashlib
    h = hashlib.sha256()
    for p in sorted(W.PAGE_DIR.glob('*')) + [W.PAGE.frame]:
        if p.is_file():
            h.update(p.name.encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:12]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--port', type=int, default=8791)
    ap.add_argument('--bind', default='127.0.0.1')
    ap.add_argument('--fixture', type=Path, default=L.FIXTURE)
    a = ap.parse_args(argv)
    srv, _, _ = serve(a.fixture, a.port, a.bind)
    print(f'lab chat: http://{a.bind}:{srv.server_address[1]}/lab/chat', flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        srv.stop()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
