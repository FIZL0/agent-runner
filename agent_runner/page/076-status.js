/* F426e: Status: the run (its controls), the agents that work, what merges, and usage. A row of the lists `working` and
   `merging` opens in place (S.taskOpen[list]: the task's id, or an idle slot's name), one per list, to what it says and its
   options, Chat last. S.readTask: the open row whose task text shows ('working:F1') */
function slotRow(s){
  const list='working', key=s.task||s.name, open=taskIsOpen(list,key), k=`slot:${s.name}:${s.task||''}`;
  const head=words=>`<button class="fold" data-task="${esc(key)}" data-list="${list}" aria-expanded="${open}"><span class="who">${esc(s.name)}</span>${words}<span class="chev">${I.chev}</span></button>`;
  if(!s.task)return `<div class="srow" data-k="${esc(k)}">${head('<span class="grow small">Idle</span>')}${open?foldIn(k,idleBody(s)):''}</div>`;
  const w=lastWords(s.name), tc=taskControlsOn(s)?controlsOf('task'):[], id=s.task;
  const body=()=>`${w?`<div class="quote">${esc(w)}</div>`:'<div class="small">It has said nothing yet.</div>'}<div class="btns"><button class="btn" data-thread="${esc(s.name)}">Open session</button>${readBtn(list,id)}${tc.map(c=>`<button class="btn${ctlBusy(c.key,id)?' busy':''}" data-ctl="${esc(c.key)}" data-tid="${esc(id)}">${esc(c.label)}</button>`).join('')}${chatBtn({id})}</div>${tc.filter(c=>S.sure===c.key+':'+id).map(c=>ctlSure(c,id)).join('')}${readText(list,id)}`;
  return `<div class="srow" data-k="${esc(k)}">${head(`${taskChip(id)}<span class="grow"><b class="ell">${esc(s.title||id)}</b><span class="status" data-k="st:${esc(s.name)}" data-v="${esc(s.state)}"><span class="livedot"></span>${slotWord(s)}</span></span>`)}${open?foldIn(k,body()):''}</div>`;
}
/* B852: what a working slot does: its task's gate runs (Testing), waits its turn (Waiting to test), else Working */
function slotWord(s){
  const min=s.minutes!=null?` · ${s.minutes} min`:'';
  if(s.suspended)return s.suspended; /* B904: the agent met the usage limit; it resumes after the reset */
  return s.gate==='waiting'?'Waiting to test':s.gate==='testing'?(s.paused?'Gate paused':'Testing')+min:(s.paused?'Paused':'Working')+min;  // B1292
}
/* an idle slot: why, and Remove a slot (the run takes the last one) */
function idleBody(s){
  const c=controlOf('slot_remove'), n=+S.snap.slots||0, last='s'+n;
  return `<div class="small">${esc(idleWhy(S.snap,mergeRows(S.snap).map(m=>m.id)))}</div>${c&&n>1?`${s.name!==last&&sessionOf(last)&&sessionOf(last).task?`<div class="small">Removing one takes ${esc(last)}, which finishes its task first.</div>`:''}<div class="btns"><button class="btn${ctlBusy('slot_remove')?' busy':''}" data-ctl="slot_remove">Remove a slot</button></div>`:''}`;
}
/* F766: a batch merge as one framed group, its tasks saying Merging; the tasks that wait on it after the frame */
function mergeGroupHTML(g){
  if(g.rows.length<2)return mergeRow(g.rows[0]);
  return `<div class="mgroup" data-k="mgroup:${esc(g.rows[0].batch)}"><div class="mghead small">Merging together · one gate run · ${g.rows.length} tasks</div>${g.rows.map(m=>mergeRow(m,'Merging')).join('')}</div>${g.waiters.map(m=>mergeRow(m,'Waits for the merge above')).join('')}`;
}
function mergeRow(m,word){
  const list='merging', open=taskIsOpen(list,m.id), k='merge:'+m.id, mq=typeof mqWords==='function'?mqWords(S.snap,m.id):'';  // B1156
  const go=m.slot?`<button class="btn" data-thread="${esc(m.slot)}">Open session</button>`:m.link?`<a class="btn" href="${esc(m.link)}" target="_blank" rel="noopener">Open session ${I.ext}</a>`:'';
  return `<div class="srow" data-k="${esc(k)}"><button class="fold" data-task="${esc(m.id)}" data-list="${list}" aria-expanded="${open}">${taskChip(m.id)}<span class="grow"><b class="ell">${esc(m.title||m.id)}</b>${word?`<span class="status calm">${word==='Merging'?'<span class="livedot"></span>':''}${esc(word)}</span>`:`<span class="status" data-k="mqw:${esc(m.id)}"><span class="livedot"></span>${esc(mq||'Finishing up')}</span>`}</span><span class="chev">${I.chev}</span></button>${open?foldIn(k,`<div class="quote" data-k="${esc(k)}:step" data-v="${esc(m.step||'')}">${esc(/^\d*$/.test(m.step||'')?(mq||'Not merged yet'):m.step)}</div><div class="btns">${go}${readBtn(list,m.id)}${chatBtn(m)}</div>${readText(list,m.id)}`):''}</div>`;
}
/* F420: PR mode's open pull requests: each row a link to GitHub */
const prRow=r=>`<a class="srow prlink" data-k="pr:${r.number}" href="${esc(r.url)}" target="_blank" rel="noopener"><span class="row">${taskChip(r.ids[0])}<span class="grow"><b class="ell">${esc(r.title)}</b><span class="status" data-k="prs:${r.number}" data-v="${esc(r.state)}">#${r.number} · ${esc(r.state)}</span></span>${I.ext}</span></a>`;
/* Read task: the task's text (openTask() has asked for it), under the row's options */
const readBtn=(list,id)=>`<button class="btn" data-readtask="${esc(list+':'+id)}" aria-expanded="${S.readTask===list+':'+id}">Read task</button>`;
function readText(list,id){
  const t=S.tasks[id], k='read:'+list+':'+id;
  return S.readTask!==list+':'+id?'':foldIn(k,t&&t.text?taskNote(t.text,k):t&&t.err?(t.old?oldRunHTML(t.err):`<div class="small v-bad">${esc(t.err)}</div>`):'<div class="small">Loading…</div>');
}
/* B1136: a stalled run says why at the top of Status, with what unblocks it (its control, one .pri button) */
function stalledHTML(){
  const w=S.snap.stalled, c=w&&w.act&&controlOf(w.act);
  if(!w||!w.words)return '';
  return card(`<div class="small v-warn">Stalled</div><div>${esc(w.words)}</div><div class="small">${w.ids.map(taskChip).join(' ')}</div>${c?`<div class="btns"><button class="btn pri${ctlBusy(c.key)?' busy':''}" data-ctl="${esc(c.key)}">${esc(c.label)}</button></div>`:''}`,'','data-k="stalled"');
}
/* F767f: the merge queue in order, each entry's state, under a heading of how many gates run at once */
function queueHTML(q){
  const head=`<div class="mghead small" data-k="mq:head">${q.rows.length} in order · ${q.running} of ${q.gates||'?'} gates running</div>`;
  return card(head+q.rows.map(r=>`<div class="srow" data-k="mq:${esc(r.id)}"><span class="row"><span class="who">${r.place}</span>${taskChip(r.id)}<span class="grow"><b class="ell">${esc(r.title||r.id)}</b><span class="status${r.state==='testing'?'':' calm'}" data-k="mqs:${esc(r.id)}" data-v="${esc(r.state)}">${r.state==='testing'?'<span class="livedot"></span>':''}${esc(r.words)}</span></span></span></div>`).join(''),'','data-k="mqueue"');
}
function statusHTML(){
  const use=S.snap.usage||[], ms=mergeRows(S.snap), mq=S.snap.merge_queue||{rows:[]}, ws=slots().filter(s=>s.state!=='merging'), sec=(name,h)=>`<div class="sec">${name}<span class="ln"></span></div>${h}`;
  return `<div class="col">${ttydLine()}${stalledHTML()}
    ${sec('Run',controlsCard())}
    ${sec('Working',ws.length?card(ws.map(slotRow).join(''),'','data-k="working"'):emptyCard('No agent is working.'))}
    ${(mq.rows||[]).length?sec('Merge queue',queueHTML(mq)):sec('Finishing up',ms.length?card(mergeGroups(ms).map(mergeGroupHTML).join(''),'','data-k="merging"'):emptyCard('Nothing is finishing up.'))}
    ${(S.snap.prs||[]).length?sec('Pull requests',card(S.snap.prs.map(prRow).join(''),'','data-k="prs"')):''}
    ${sec('Usage',use.length?card(use.map(u=>meterHTML({name:u.name,pct:u.pct,said:u.pct+'%'})).join(''),'','data-k="usage"'):emptyCard('No usage read yet.'))}</div>`;
}
document.addEventListener('click',e=>{
  const x=e.target.closest('[data-readtask]');if(!x)return;
  S.readTask=S.readTask===x.dataset.readtask?'':x.dataset.readtask;render(true);
});
