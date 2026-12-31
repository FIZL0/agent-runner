const card=(h,cls='',attr='')=>`<div class="card ${cls}" ${attr}>${h}</div>`;
/* F82: the run controls, from the snapshot's one list (ui_model.RUN_CONTROLS); F124: the everyday ones on the Run card,
   the rest in the More… sheet; one with a confirm question asks in place first */
const controlsOf=w=>(S.snap.controls||[]).filter(c=>c.where===w);
const controlOf=k=>(S.snap.controls||[]).find(c=>c.key===k);
const ctlBusy=(k,tid)=>S.ob.some(x=>x.ctl===k+':'+(tid||'')&&x.state==='sending');
/* a confirm, asked where the control stands (docs/STYLE.md): attr, the Yes button's own data- attributes */
const sureHTML=(q,yes,attr)=>`<div class="sure" data-k="sure" role="group"><div class="small">${esc(q)}</div><div class="btns"><button class="btn bad" ${attr} data-sure>Yes, ${esc(yes)}</button><button class="btn" data-unsure>No</button></div></div>`;
/* what a control would cut off: each slot's task and how long it has run (stop now, suspend, shut down; Cancel, its own task) */
function cutsOff(c,tid){
  if(c.key==='task_cancel'){const s=slots().find(s=>s.task===tid);return s&&s.minutes!=null?`${tid} has worked ${s.minutes} min in ${s.name}. `:''}  // F426d
  if(!['stop_now','suspend','shutdown'].includes(c.key)||c.key===(S.snap.run||{}).power)return '';
  const ws=working_();return ws.length?`Cuts off ${ws.map(w=>`${w.task} in ${w.name}${w.minutes!=null?` (${w.minutes} min in)`:''}`).join(', ')}. `:'';
}
const ctlSure=(c,tid)=>sureHTML(cutsOff(c,tid)+((((S.snap.queue||[]).find(q=>tid&&q.id===tid)||{}).asks||{})[c.key]||c.confirm.split('{id}').join(tid||'')),c.label.charAt(0).toLowerCase()+c.label.slice(1),`data-ctl="${esc(c.key)}" data-tid="${esc(tid||'')}"`);
/* C34: a panel's row actions ('queue', 'release': ui_model.RUN_CONTROLS' `where`): the buttons for a row's `acts` (the
   keys ui_model allowed on it), each through the one data-ctl handler, and the confirm one asks in place */
const obActs=(x,where)=>{const w=x.ctl?(controlOf(x.ctl.split(':')[0])||{}).where:'';return w==='queuemenu'?where==='queue'&&x.state==='failed':!!x.ctl&&w===where};  // F429b: the row itself shows a row menu's act
const obRun=x=>!!x.ctl&&!['queue','queuemenu','shelved','release','need','concept'].includes((controlOf(x.ctl.split(':')[0])||{}).where);
const actBtns=(acts,tid,labels={},pri='',icons={})=>(acts||[]).map(controlOf).filter(Boolean).map(c=>`<button class="btn${c.key===pri?' pri':''}${ctlBusy(c.key,tid)?' busy':''}" data-ctl="${esc(c.key)}" data-tid="${esc(tid)}">${I[icons[c.key]]||''}${esc(labels[c.key]||c.label)}</button>`).join('');
/* F180: a Needs you row's fixed answers among its actions (the first is the main button; a pitch draws only that one,
   Not this… has the rest), and its other actions */
const isAnswer=k=>!!(controlOf(k)||{}).answer;
/* F181c: what its answer buttons say ('Full (recommended)'); what is sent is the row's labels ('Full') */
const ansWords=(n,ks)=>Object.fromEntries(ks.map((k,j)=>[k,((n.answers||[])[j]||{}).label]).filter(x=>x[1]));
const ansBtns=n=>{const ks=(n.acts||[]).filter(isAnswer);return actBtns(n.label==='PITCH'?ks.slice(0,1):ks,n.id,{...n.labels,...ansWords(n,ks)},ks[0])};
const restBtns=(n,icons)=>actBtns((n.acts||[]).filter(k=>!isAnswer(k)&&!needCorner(k)),n.id,n.labels,'',icons);
const actSure=(acts,tid)=>(acts||[]).map(controlOf).filter(c=>c&&S.sure===c.key+':'+tid).map(c=>ctlSure(c,tid)).join('');
/* F168: the shared tools in words, the same as status says */
const toolsWords=ts=>'Tools: '+ts.map(t=>`${t.label}: ${t.words}`).join(' · ');
/* Run controls: the Run card; B763a: each with its icon; F426e: the slots' rows are in Working (076-status.js) (docs/STYLE.md, Run card) */
const CTL_ICON={start:'play',go_on:'play',pause:'pause',stop:'stop',stop_now:'stop',stop_undo:'undo',slot_add:'plus',slot_remove:'minus'};
function controlsCard(){
  const run=S.snap.run||{}, up=S.snap.up!==false;
  const said=!up?'No run is up.':[run.paused?'Paused: everything held':'',run.stopping?'Stopping: the running tasks finish, nothing new starts':'',run.forced?'Usage caps off':'',run.power?`${run.power==='suspend'?'Suspends':'Shuts down'} once it stops`:''].filter(Boolean).join(' · ')||'Running';
  const mark=up&&run.mark?`<span class="small" data-k="heldmark"> · ${esc(run.mark)}</span>`:'', herr=S.heldErr?`<div class="small v-bad" data-k="heldErr">${esc(S.heldErr)}</div>`:'';  // B851a
  const b=cardControls(S.snap).map(k=>{const c=controlOf(k);return c?`<button class="btn ${k==='start'||k==='go_on'||k==='stop_undo'?'acc':''}${ctlBusy(k)?' busy':''}" data-ctl="${esc(k)}">${I[CTL_ICON[k]]||''}${esc(k==='stop'?'Stop':k==='stop_now'&&run.stopping?'Force stop now':c.card_label||c.label)}</button>`:''}).join('');
  const cs=cardControls(S.snap).map(controlOf).find(c=>c&&c.confirm&&S.sure===c.key), sure=cs?ctlSure(cs):'';  // F657: Force stop asks on the card
  return card(`<div class="row"><div class="grow"><b>Run</b><div class="small" data-k="runsaid" data-roll data-v="${esc(said)}">${esc(said)}${mark}</div></div>${up?(w=>`<span class="small" data-k="slotsof" data-roll data-v="${w}">${w}</span>`)(`${working_().length} of ${S.snap.slots||0} slot${S.snap.slots===1?'':'s'}`):''}</div>
    ${S.snap.no_settings?`<div class="small" data-k="nosettings"><span class="v-warn">${esc(S.snap.no_settings)}</span></div>`:''}
    ${S.snap.usage_held?`<div class="small" data-k="usageheld"><span class="v-warn">${esc(S.snap.usage_held)}</span></div>`:''}
    ${S.snap.agent_problem?`<div class="small" data-k="agentproblem"><span class="v-warn">${esc(S.snap.agent_problem)}</span></div>`:''}
    ${S.snap.unpushed?`<div class="small" data-k="unpushed" data-v="${esc(S.snap.unpushed)}">${esc(S.snap.unpushed)}</div>`:''}
    ${S.snap.pr_limit?`<div class="small" data-k="prlimit" data-v="${esc(S.snap.pr_limit)}">${esc(S.snap.pr_limit)}</div>`:''}
    ${(S.snap.goal_held||[]).length?(w=>`<div class="small" data-k="goalheld" data-v="${esc(w)}"><span class="v-warn">${esc(w)}</span></div>`)('Held for your OK under Needs you: '+S.snap.goal_held.map(h=>`${h.task} (goal ${h.goal})`).join(', ')):''}
    ${(S.snap.tools||[]).length?`<div class="small" data-k="tools" data-v="${esc(toolsWords(S.snap.tools))}">${esc(toolsWords(S.snap.tools))}</div>`:''}
    ${herr}${obCards(obRun)}${controlsOf('run').length?`<div class="btns tight" role="group" aria-label="Run controls">${b}<button class="btn" data-sheet="run">${I.dots}More…</button></div>${sure}`:''}`,'','data-k="run"');
}
