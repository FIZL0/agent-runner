"""F606b: Home's Goals section (agent_runner/web_goal.py, agent_runner/page/079-home-goal.*)."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from _check import FAILED, check, eq

from agent_runner import goal
from agent_runner import state as S
from agent_runner import ui_model as U
from agent_runner import web as W  # noqa: F401  its import registers the actions
from agent_runner import web_goal as WG

check('goal_new' in U.ACTIONS and 'goal_list' in U.ACTIONS, 'actions registered')
check('goal_new' not in W.WEB_REFUSED and 'goal_list' not in W.WEB_REFUSED, 'allowed on the web')

with tempfile.TemporaryDirectory() as d:
    old = S.C
    S.C = SimpleNamespace(notes=lambda *p: Path(d).joinpath(*p), done=Path(d) / 'DONE.md', todo=Path(d) / 'TODO.md')
    try:
        eq(WG.goal_new('  ')['ok'], False, 'empty text refused')
        eq(WG.goal_list()['goals'], [], 'no goals')
        r = WG.goal_new('Make the app faster')
        check(r['ok'] and r['out'] == 'Goal G1 started', 'started')
        Path(d, 'TODO.md').write_text('# T\n\n- [ ] **F9** Cache the list | files: a.py\n')
        goal.mark(Path(d), 'G1', task='F9')
        gs = WG.goal_list()['goals']
        eq([g['id'] for g in gs], ['G1'], 'listed')
        eq(gs[0]['tasks'][0]['id'], 'F9', 'its task')
        check('Cache the list' in gs[0]['tasks'][0]['title'], 'task title')
        goal.mark(Path(d), 'G1', state='met')
        eq(WG.goal_list()['goals'], [], 'met goal not listed')
        # F622: pause, resume, delete through the web actions
        WG.goal_new('Second goal')
        goal.mark(Path(d), 'G2', task='F9')
        check(WG.goal_pause('G2')['ok'], 'paused')
        eq(WG.goal_list()['goals'][0]['state'], 'paused', 'listed paused')
        check(WG.goal_resume('G2')['ok'], 'resumed')
        eq(WG.goal_pause('G7')['ok'], False, 'no such goal')
        old_s, old_d, gone = WG._started, WG._drop, []
        WG._started, WG._drop = (lambda t: False), gone.append
        try:
            r = WG.goal_delete('G2')
        finally:
            WG._started, WG._drop = old_s, old_d
        check(r['ok'] and 'dropped F9' in r['out'], 'deleted, F9 dropped', r)
        eq(gone, ['F9'], 'its task not started dropped')
        eq(WG.goal_list()['goals'], [], 'deleted goal gone')
    finally:
        S.C = old
check(all(a in U.ACTIONS and a not in W.WEB_REFUSED for a in ('goal_pause', 'goal_resume', 'goal_delete')), 'F622 actions')

page = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'
js = (page / '079-home-goal.js').read_text()
check('goalHTML' in (page / '090-chats.js').read_text(), 'Home draws Goals')
check("'goal_new'" in js and "tq('goals')" in js, 'page uses goal_new and GET /goals')
# F621: + Goal stands where work is added, not low on Home
chats = (page / '090-chats.js').read_text()
chips = chats[chats.index('function homeChips'):]
chips = chips[:chips.index('\n}')]
check('data-about="new"' in chips and 'data-goal="open"' in chips, 'Home chips: Add a task and + Goal')
full = chats[chats.index('function homeHTML'):]
full = full[:full.index('\n}')]
home = chats[chats.index('${homeChips()}'):]
home = home[:home.index('</div>`')]
check(home.index('goalFormHTML') < home.index('goalHTML'), 'goal box under the chips')
check(full.index('needsSec') < full.index('goalHTML'), 'goals listed after Needs you (F669: Needs you first)')
check('data-goal="open"' not in js[js.index('function goalHTML'):js.index('function goalsHTML')], 'no big Goal button in the list')
work = (page / '145-work.js').read_text()
head = work[work.index('const workAddBtns'):]
head = head[:head.index('\n')]
check('data-about="new"' in head and 'data-goal="open"' in head and 'data-workfold' not in head, 'Up next head: + Task, + Goal, outside the fold')
fold = work[work.index('function workFold'):]
fold = fold[:fold.index('\n}')]
check(fold.index('</button>') < fold.index('workAddBtns()') and "k==='upnext'" in fold, 'buttons after the fold button, Up next only')
check('goals:1' in work and "['goals','Goals',gs.length,card(gs.map(goalRow)" in work, 'Work: Goals section, open by default, rows by goalRow')
GOAL_DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50));try{
takeSnap(JSON.parse(JSON.stringify(FAKE)));
for(const v of ['home','plan']){S.thread=null;S.view=v;render(true);await wait(200);
  const b=v==='home'?document.querySelector('.homechips [data-goal="open"]'):document.querySelector('.secadd [data-goal="open"]');
  if(!b){out[v]={missing:true};continue}
  const fold=document.querySelector('[data-workfold="upnext"]'), was=fold&&fold.getAttribute('aria-expanded');
  b.click();await wait();let t=document.querySelector('[data-goaltext]');
  t.value='Make it fast';t.dispatchEvent(new Event('input',{bubbles:true}));t.setSelectionRange(4,4);
  render(true);await wait();const n=document.querySelector('[data-goaltext]'), f=document.querySelector('[data-workfold="upnext"]');
  out[v]={same:n===document.activeElement,text:n.value,at:n.selectionStart,fold:was===(f&&f.getAttribute('aria-expanded')),boxes:document.querySelectorAll('[data-goaltext]').length};
  document.querySelector('[data-goal="close"]').click();await wait()}
S.thread=null;S.view='home';GL.at=Date.now();GL.list=[{id:'G1',text:'Be fast',state:'open',tasks:[]},{id:'G2',text:'Be calm',state:'paused',tasks:[]}];render(true);await wait();
const g1=()=>document.querySelector('[data-k="goal:G1"]'),g2=document.querySelector('[data-k="goal:G2"]');
out.btns={pause:!!g1().querySelector('[data-goal="pause"]'),resume:!!g2.querySelector('[data-goal="resume"]'),paused:g2.textContent.includes('Paused')};
g1().querySelector('[data-goal="sure"]').click();await wait();
out.btns.sure=!!g1().querySelector('[data-goal="delete"][data-sure]');
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def goal_page_check():
    """a redraw while the goal box has focus keeps its focus, words and caret, on Home and on Work"""
    import json
    import re
    import shutil
    import subprocess
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page check is skipped)')
        return
    import test_web_question_long as L
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', GOAL_DRIVER + '</body>', 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        f = Path(tmp) / 'goal.html'
        f.write_text(html, encoding='utf-8')
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=1280,800', f'--user-data-dir={tmp}/chrome',
                            '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'the page runs', o.get('error'))
    for v in ('home', 'plan'):
        eq(o.get(v), {'same': True, 'text': 'Make it fast', 'at': 4, 'fold': True, 'boxes': 1}, f'{v}: a redraw keeps the goal box focused, its words and caret; one box; no fold')
    eq(o.get('btns'), {'pause': True, 'resume': True, 'paused': True, 'sure': True}, 'F622: Pause, Resume on a paused goal, Delete asks first')


goal_page_check()
check('Goals' in (Path(__file__).resolve().parent.parent / 'docs' / 'style' / 'parts.md').read_text(), 'STYLE rule')
sys.exit(1 if FAILED else 0)
