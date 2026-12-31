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
  const said0=!up?'No run is up.':[run.paused?'Paused: everything held':'',run.stopping?'Stopping: the running tasks finish, nothing new starts':'',run.forced?'Usage caps off':'',run.power?`${run.power==='suspend'?'Suspends':'Shuts down'} once it stops`:''].filter(Boolean).join(' · ')||'Running';
  const said=up&&run.mark?run.mark:said0;  // B1301: a held press is the one state line ('Going on…'), the same height
  const mark=up&&run.mark?`<span data-k="heldmark"></span>`:'', herr=S.heldErr?`<div class="small v-bad" data-k="heldErr">${esc(S.heldErr)}</div>`:'';  // B851a
  /* B1301: each keeps one place with its twin; a failed one is one line under the buttons, with Retry and Discard */
  const ctlTwin=k=>({pause:'go_on',go_on:'pause',stop:'stop_undo',stop_undo:'stop'})[k]||k, fx=S.ob.filter(y=>obRun(y)&&y.state==='failed').pop();
  const fail=fx?`<div class="row ctlfail" data-k="ctlfail" data-v="${esc(fx.cid)}"><span class="small v-bad grow">${esc(fx.say)}: ${esc(obState(fx))}</span><span class="btns tight">${obBtns(fx)}</span></div>`:'';
  const b=cardControls(S.snap).map(k=>{const c=controlOf(k);if(!c)return '';const t=ctlTwin(k), words=(x,now)=>`${I[CTL_ICON[x]]||''}${esc(x==='stop'?'Stop':x==='stop_now'?(now?'Force stop now':'Force stop'):(controlOf(x)||c).card_label||(controlOf(x)||c).label)}`;
    return `<button class="btn ${k==='start'||k==='go_on'||k==='stop_undo'?'acc':''}${ctlBusy(k)||ctlBusy(t)?' busy':''}" data-ctl="${esc(k)}"><span class="ctlw"><span>${words(k,run.stopping)}</span>${t!==k||k==='stop_now'?`<span aria-hidden="true">${words(t,!run.stopping)}</span>`:''}</span></button>`}).join('');  // B1301: each keeps the box of its widest words
  const cs=cardControls(S.snap).map(controlOf).find(c=>c&&c.confirm&&S.sure===c.key), sure=cs?ctlSure(cs):'';  // F657: Force stop asks on the card
  return card(`<div class="row"><div class="grow"><b>Run</b><div class="small" data-k="runsaid" data-roll data-v="${esc(said)}">${esc(said)}${mark}</div></div>${up?(w=>`<span class="small" data-k="slotsof" data-roll data-v="${w}">${w}</span>`)(`${working_().length} of ${S.snap.slots||0} slot${S.snap.slots===1?'':'s'}`):''}</div>
    ${S.snap.no_settings?`<div class="small" data-k="nosettings"><span class="v-warn">${esc(S.snap.no_settings)}</span></div>`:''}
    ${S.snap.usage_held?`<div class="small" data-k="usageheld"><span class="v-warn">${esc(S.snap.usage_held)}</span></div>`:''}
    ${S.snap.agent_problem?`<div class="small" data-k="agentproblem"><span class="v-warn">${esc(S.snap.agent_problem)}</span></div>`:''}
    ${S.snap.unpushed?`<div class="small" data-k="unpushed" data-v="${esc(S.snap.unpushed)}">${esc(S.snap.unpushed)}</div>`:''}
    ${S.snap.pr_limit?`<div class="small" data-k="prlimit" data-v="${esc(S.snap.pr_limit)}">${esc(S.snap.pr_limit)}</div>`:''}
    ${(S.snap.goal_held||[]).length?(w=>`<div class="small" data-k="goalheld" data-v="${esc(w)}"><span class="v-warn">${esc(w)}</span></div>`)('Held for your OK under Needs you: '+S.snap.goal_held.map(h=>`${h.task} (goal ${h.goal})`).join(', ')):''}
    ${(S.snap.tools||[]).length?`<div class="small" data-k="tools" data-v="${esc(toolsWords(S.snap.tools))}">${esc(toolsWords(S.snap.tools))}</div>`:''}
    ${controlsOf('run').length?`<div class="btns tight" role="group" aria-label="Run controls">${b}<button class="btn" data-sheet="run">${I.dots}More…</button></div>${sure}`:''}${herr}${fail}`,'','data-k="run"');
}
