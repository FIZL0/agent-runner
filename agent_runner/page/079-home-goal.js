/* F606b: Home's Goals section: the Goal button starts a goal from its text (goal_new), and each open goal is listed
   with its tasks (goal_list, asked again at most every GL_MS while Home is drawn).
   GL.list: the open goals (null until first read), GL.open: where the text box is shown ('home', 'work' or false), GL.busy: a start under way */
const GL={list:null,at:0,open:false,busy:false,text:'',acting:null};
const GL_MS=30000;
async function goalLoad(){
  GL.at=Date.now();
  try{const r=await fetch(tq('goals'));
    const j=await r.json();if(j&&j.ok){GL.list=j.goals||[];render(true)}}catch(e){}
}
function goalRow(g){
  const ts=(g.tasks||[]).map(t=>`<div class="lrow">${taskChip(t.id)}<span class="grow ell">${esc(t.title||t.id)}</span></div>`).join('');
  const id=esc(g.id),paused=g.state==='paused',busy=GL.acting===g.id?' busy':'';
  /* F622: Pause (Resume when paused) and Delete, asked in place first; a paused goal says so under its text */
  const btns=S.sure==='goal:'+g.id?sureHTML(`Delete goal "${g.text}"? Its tasks not started yet are dropped; running and merged ones stay.`,'delete',`data-goal="delete" data-gid="${id}"`)
    :`<div class="btns"><button class="btn${busy}" data-goal="${paused?'resume':'pause'}" data-gid="${id}">${paused?'Resume':'Pause'}</button><button class="btn" data-goal="sure" data-gid="${id}">Delete</button><button class="btn" data-goal="chat" data-gid="${id}">Chat</button></div>`;
  return `<div class="goalrow" data-k="goal:${id}"><b>${esc(g.text)}</b>${paused?'<div class="small">Paused: files no tasks and starts none</div>':''}${ts||'<div class="small">No tasks yet</div>'}${btns}</div>`;
}
/* F621: the goal text box, shown only where + Goal was tapped (GL.open: 'home' or 'work'). No typed word is in its
   markup: data-f="goaltext" lets keepFields() keep its words, focus and caret over a redraw (a goal list read, a snapshot) */
function goalFormHTML(where){
  return GL.open===where?card(`<label class="small" for="goaltext">What should be true when it is done?</label><textarea id="goaltext" rows="3" data-f="goaltext" data-goaltext></textarea>
    <div class="btns"><button class="btn acc${GL.busy?' busy':''}" data-goal="start">Start goal</button><button class="btn" data-goal="close">Cancel</button></div>`,'','data-k="goalform"'):'';
}
/* the open goals, read again at most every GL_MS while a page that lists them is drawn (Home, Work's Goals section) */
function goalRows(){if(Date.now()-GL.at>GL_MS)goalLoad();return GL.list||[]}
/* the open goals, listed on Home after Needs you; no section with none open */
function goalHTML(){
  const gs=goalRows();
  return gs.length?`<div class="sec">Goals · ${gs.length}<span class="ln"></span></div>${card(gs.map(goalRow).join(''),'','data-k="goals"')}`:'';
}
/* named handlers, not the page's usual inline `addEventListener('click',async e=>{` form: tests cut the page at that text */
const goalInput=e=>{if(e.target.matches&&e.target.matches('[data-goaltext]'))GL.text=e.target.value};
document.addEventListener("input",goalInput);
document.addEventListener("click",e=>goalClick(e));
async function goalClick(e){
  const b=e.target.closest('[data-goal]');if(!b||GL.busy)return;
  const how=b.dataset.goal;
  if(how==='open'){GL.open=b.closest('.secadd,.workadds')?'work':S.view==='goals'&&!S.thread?'tab':'home';S.f.goaltext=GL.text;render(true);const t=document.querySelector('[data-goaltext]');if(t)t.focus();return}
  if(how==='close'){GL.open=false;render(true);return}
  if(how==='chat'){goalChat(b.dataset.gid);return}  // F629
  if(how==='sure'){S.sure='goal:'+b.dataset.gid;render(true);return}
  if(['pause','resume','delete'].includes(how)){
    const gid=b.dataset.gid;S.sure=null;GL.acting=gid;render(true);
    const j=await act('goal_'+how,{id:gid});
    GL.acting=null;
    if(j&&j.ok)toast(j.out||'Done');
    goalLoad();render(true);return
  }
  if(how==='start'){
    if(!GL.text.trim()){toast('Say what the goal is',true);return}
    GL.busy=true;render(true);
    const j=await act('goal_new',{text:GL.text});
    GL.busy=false;
    if(j&&j.ok){GL.open=false;GL.text='';S.f.goaltext='';toast(j.out||'Goal started');goalLoad()}
    render(true);
  }
}
/* F629: the Goals tab in the left rail: every open or paused goal with its state, + Goal to add one, and on each its
   Chat: a new chat whose first message says which goal it is about (web_goal.goal_lead), so the control session it
   starts can reword, split or re-aim that goal */
I.goals=ic('<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r=".6"/>');
function goalsHTML(){
  const gs=goalRows();
  const list=GL.list===null?'<div class="small">Loading goals…</div>':gs.length?gs.map(goalRow).join(''):'<div class="none">No goals yet. A goal is an outcome: the run queues tasks toward it until it is met.</div>';
  return `<div class="col"><div class="sec">Goals${gs.length?' · '+gs.length:''}<span class="ln"></span></div><div class="btns"><button class="btn" data-goal="open">+ Goal</button></div>${goalFormHTML('tab')}${card(list,'','data-k="goals"')}${watchersHTML()}</div>`;
}
function goalChat(gid){
  const g=(GL.list||[]).find(x=>x.id===gid);if(!g)return;
  S.ctx={kind:'goal',id:g.id,title:g.text,label:`Goal: ${g.text}`,lead:g.lead};
  open(ctxKey(S.ctx));const ta=document.querySelector('[data-in]');if(ta)kbFocus(ta);
}
/* F640 (concept K37): Watchers in the Goals tab, under the goals: each with its mode, what it checks and its last
   check; Pause/Resume, Delete (asked in place) and Chat as a goal's. + Watcher opens a form: what for, the check
   (until kinds or url:), the mode. A chat files one with `run watch add` too. WA.list: null until first read */
const WA={list:null,at:0,open:false,acting:null};
async function watcherLoad(){
  WA.at=Date.now();
  try{const r=await fetch(tq('act'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'watcher_list',args:{}})});
    const j=await r.json();if(j&&j.ok){WA.list=j.watchers||[];render(true)}}catch(e){}
}
function watcherRows(){if(Date.now()-WA.at>GL_MS)watcherLoad();return WA.list||[]}
function watcherRow(w){
  const id=esc(w.id),paused=w.state==='paused',busy=WA.acting===w.id?' busy':'';
  const last=w.last?`Last check: ${esc(w.last.result)}, ${esc(w.last.words||'')}`:'Not checked yet';
  const btns=S.sure==='watcher:'+w.id?sureHTML(`Delete watcher "${w.text}"? It stops checking.`,'delete',`data-watch="delete" data-wid="${id}"`)
    :`<div class="btns"><button class="btn${busy}" data-watch="${paused?'resume':'pause'}" data-wid="${id}">${paused?'Resume':'Pause'}</button><button class="btn" data-watch="sure" data-wid="${id}">Delete</button><button class="btn" data-watch="chat" data-wid="${id}">Chat</button></div>`;
  return `<div class="goalrow" data-k="watcher:${id}"><b>${esc(w.text)}</b>${paused?` <span class="pill">Paused${w.why?' · '+esc(w.why):''}</span>`:''}<div class="small">${esc(w.about||'')}</div><div class="small">${last}</div>${btns}</div>`;
}
function watcherFormHTML(){
  return WA.open?card(`<label class="small" for="watchtext">What to watch for, and what to do then</label><textarea id="watchtext" rows="2" data-f="watchtext"></textarea>
    <label class="small" for="watchcheck">Check (reply:OWNER/REPO#N, url:https://…, ci:BRANCH, date:YYYY-MM-DD, check:NAME; empty for agent on timer)</label><input class="fld" id="watchcheck" data-f="watchcheck" autocomplete="off" autocapitalize="off" spellcheck="false">
    <label class="small" for="watchmode">Mode</label><select class="fld" id="watchmode" data-f="watchmode"><option value="agent">Check then agent</option><option value="check">Check only: notify me</option><option value="timer">Agent on timer</option></select>
    <label class="small" for="watchthen">Then, for check only (notify, task, or step:NAME to run a named check's command)</label><input class="fld" id="watchthen" data-f="watchthen" placeholder="notify" autocomplete="off" autocapitalize="off" spellcheck="false">
    <label class="small" for="watchevery">Every (minutes)</label><input class="fld" id="watchevery" data-f="watchevery" type="number" min="1" placeholder="10">
    <label class="small" for="watchcap">Agent sessions a day at most</label><input class="fld" id="watchcap" data-f="watchcap" type="number" min="1" placeholder="3">
    <label class="small"><input type="checkbox" id="watchkeep"> Keep watching after it fires</label>
    <div class="btns"><button class="btn acc" data-watch="add">Add watcher</button><button class="btn" data-watch="close">Cancel</button></div>`,'','data-k="watchform"'):'';
}
function watchersHTML(){
  const ws=watcherRows();
  const list=WA.list===null?'<div class="small">Loading watchers…</div>':ws.length?ws.map(watcherRow).join(''):'<div class="none">No watchers yet. A watcher checks something on a schedule and acts when it changes.</div>';
  return `<div class="sec">Watchers${ws.length?' · '+ws.length:''}<span class="ln"></span></div><div class="btns"><button class="btn" data-watch="open">+ Watcher</button></div>${watcherFormHTML()}${card(list,'','data-k="watchers"')}`;
}
document.addEventListener("click",e=>watcherClick(e));
async function watcherClick(e){
  const b=e.target.closest('[data-watch]');if(!b)return;
  const how=b.dataset.watch,wid=b.dataset.wid;
  if(how==='open'){WA.open=true;render(true);const t=document.getElementById('watchtext');if(t)t.focus();return}
  if(how==='close'){WA.open=false;render(true);return}
  if(how==='sure'){S.sure='watcher:'+wid;render(true);return}
  if(how==='chat'){const w=(WA.list||[]).find(x=>x.id===wid);if(!w)return;
    S.ctx={kind:'goal',id:w.id,title:w.text,label:`Watcher: ${w.text}`,lead:w.lead};
    open(ctxKey(S.ctx));const ta=document.querySelector('[data-in]');if(ta)kbFocus(ta);return}
  if(how==='add'){
    const v=id=>{const x=document.getElementById(id);return x?x.value:''};
    const text=v('watchtext');if(!text.trim()){toast('Say what the watcher is for',true);return}
    const kp=document.getElementById('watchkeep');
    const j=await act('watcher_new',{text,check:v('watchcheck'),mode:v('watchmode')||'agent',then:v('watchthen')||'notify',every:v('watchevery'),cap:v('watchcap'),keep:!!(kp&&kp.checked)});
    if(j&&j.ok){WA.open=false;for(const k of ['watchtext','watchcheck','watchthen','watchevery','watchcap'])S.f[k]='';toast(j.out||'Watcher added');watcherLoad()}
    render(true);return
  }
  if(['pause','resume','delete'].includes(how)){
    S.sure=null;WA.acting=wid;render(true);
    const j=await act('watcher_'+how,{id:wid});
    WA.acting=null;if(j&&j.ok)toast(j.out||'Done');
    watcherLoad();render(true);
  }
}
/* F690: Work's side panel: Goals, then Watchers, each shown only when it has rows; at the top right of Work on wide
   screens, at the top (after the run bar) on a phone's single column */
/* F691: more, the rail's sections Work adds under them (Scheduled, Done, On hold) */
function workSideHTML(more=''){
  const gs=goalRows(), ws=watcherRows();
  const g=gs.length?`<div class="sec" id="workside-goals">Goals · ${gs.length}<span class="ln"></span></div>${card(gs.map(goalRow).join(''),'','data-k="goals"')}`:'';
  const w=ws.length?`<div class="sec" id="workside-watchers">Watchers · ${ws.length}<span class="ln"></span></div>${card(ws.map(watcherRow).join(''),'','data-k="watchers"')}`:'';
  return g||w||more?`<aside class="workside" aria-label="Goals, watchers and more">${g}${w}${more}</aside>`:'';
}
