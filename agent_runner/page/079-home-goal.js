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
  if(how==='open'){GL.open=b.closest('.secadd')?'work':S.view==='goals'&&!S.thread?'tab':'home';S.f.goaltext=GL.text;render(true);const t=document.querySelector('[data-goaltext]');if(t)t.focus();return}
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
  return `<div class="col">${goalFormHTML('tab')}${card(list,'','data-k="goals"')}</div>`;
}
function goalChat(gid){
  const g=(GL.list||[]).find(x=>x.id===gid);if(!g)return;
  S.ctx={kind:'goal',id:g.id,title:g.text,label:`Goal: ${g.text}`,lead:g.lead};
  open(ctxKey(S.ctx));const ta=document.querySelector('[data-in]');if(ta)kbFocus(ta);
}
