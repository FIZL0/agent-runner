/* F552: a task's or landing's text as formatted words, its tags as chips and its files a line of their own (taskTextParts) */
function taskNote(text,k){const p=taskTextParts(text);
  return `<div class="tasknote" data-k="text:${esc(k)}">${md(p.body)}${p.tags.length?`<div class="notetags">${p.tags.map(s=>`<span class="notetag">${esc(s)}</span>`).join('')}</div>`:''}${p.files.length?`<div class="small notefiles">Files: ${p.files.map(f=>`<code>${esc(f)}</code>`).join(' ')}</div>`:''}</div>`}
const taskIsOpen=(list,id)=>S.taskOpen[list]===id;
function taskRow(q,title,more='',list='queue',lead=''){
  const open=taskIsOpen(list,q.id), t=S.tasks[q.id], k=list.startsWith('wait:')?list+':'+q.id:q.id;
  const text=()=>t&&t.text?taskNote(t.text,k):t&&t.err?(t.old?oldRunHTML(t.err):`<div class="small v-bad">${esc(t.err)}</div>`):'<div class="small">Loading…</div>';
  const words=q.release?(open?relWaits:relWords)(q.release):planWords(q,S.snap.sessions,S.snap.queue);
  // B846: the words that name the chat that took it open that chat: a button of their own, under the head
  const way=q.way&&q.way.chat&&words===q.way.words?`<button class="waychat small" data-way="1" data-thread="${esc(q.way.chat)}" data-k="state:${esc(k)}"><span class="ell">${esc(words)}</span>${I.chev}</button>`:'';
  return `<button class="fold" data-task="${esc(q.id)}" data-list="${esc(list)}" aria-expanded="${open}">${taskChip(q.id)}<span class="grow"><b class="ell">${esc(title)}</b>${way?'':`<span class="small" data-k="state:${esc(k)}" data-v="${esc(q.state||'')}">${esc(words)}</span>`}</span><span class="chev">${I.chev}</span></button>${way}${open?foldIn(k,(lead||text())+more):''}`;
}
async function openTask(id,list='queue'){
  const on=!taskIsOpen(list,id);
  delete S.taskOpen['wait:'+(S.taskOpen[list]||'')];  // a release that shuts shuts its tasks
  for(const l of Object.keys(S.taskOpen))if(taskIsOpen(l,id))delete S.taskOpen[l];  // a task is open in one list: its question is asked once
  if(on)S.taskOpen[list]=id;else delete S.taskOpen[list];
  if(String(S.readTask||'').startsWith(list+':'))S.readTask='';
  render(true);
  if(!on)return;
  taskInView(id,list);
  if(/^s\d+$/.test(id))return;  // F426e: an idle slot's row, which is no task
  try{const j=await (await fetch(tq('task/'+encodeURIComponent(id)))).json();S.tasks[id]=j.ok?{text:j.text,writeup:j.writeup||''}:{err:plainOut(j,'It could not be read'),old:oldRun(j)}}
  catch(e){if(!S.tasks[id])S.tasks[id]={err:'Could not reach the run page: fold it and open it again'}}
  if(taskIsOpen(list,id))MO.folded=Date.now();  // what the press opened goes on to its words
  render(true);
}
/* F426b: the row that closed above may have taken the opened one up out of view, or under the search */
function taskInView(id,list){
  const b=$('body'), el=[...b.querySelectorAll('[data-task]')].find(x=>x.dataset.task===id&&x.dataset.list===list), bar=b.querySelector('.planq');
  if(!el)return;
  const d=el.getBoundingClientRect().top-flying(el)-b.getBoundingClientRect().top-(bar?bar.offsetHeight:0)-22;  // its card's top too
  if(d<0)scrollGlide(b,b.scrollTop+d);
}
/* a task's options: Chat is the last (F426b) */
const chatBtn=q=>`<button class="btn" data-about="plan:${esc(q.id)}">Chat</button>`;
const taskBtns=(q,acts=q.acts)=>`<div class="btns" data-k="acts:${esc(q.id)}">${actBtns(acts,q.id)}${chatBtn(q)}</div>${actSure(acts,q.id)}`;
/* F186: a release's Drop, there until it starts (ui_model's `acts`) */
const relDrop=q=>(q.acts||[]).filter(k=>k==='queue_drop');
/* F781: a task tried this run that stopped: its next step (and log) over its buttons, where Retry is */
const planCard=(q,list='queue')=>card(taskRow(q,q.title||q.id,(q.tried?`<div class="small" data-k="tried:${esc(q.id)}">Next: ${esc(q.tried.next)}${q.tried.log?` · log <code>${esc(q.tried.log)}</code>`:''}</div>`:'')+taskBtns(q),list)+rowMenu(q,list)+rowGrip(q,list),'',`data-k="task:${esc(q.id)}"`);
/* F426b: an open release: it opens to the tasks it waits for, each a row that opens too; one that waits for none, to its text */
const relWaits=r=>((r.waits||[]).length?`waits for ${r.waits.length}`:r.words)+(r.note||'');
/* B825: shut, its row never names them: on a phone they took seven lines */
const WAITS_ALL='Waits for everything above';
const relWords=r=>{const n=(r.waits||[]).length;return !n?r.words:r.everything?WAITS_ALL:`Waits for ${n} ${n===1?'task':'tasks'}`};
function releaseRow(q,list='queue'){
  const r=q.release, in_='wait:'+q.id;
  const one=w=>{const t=(S.snap.queue||[]).concat(S.snap.shelved||[]).find(x=>x.id===w.id);
    return `<div class="srow" data-k="${esc(in_)}:${esc(w.id)}">${taskRow(t||{...w,state:'open'},(t||w).title||w.id,t?taskBtns(t).replace('data-k="acts:',`data-k="acts:${esc(in_)}:`):'',in_)}</div>`};
  return taskRow(q,r.title||q.title||q.id,taskBtns(q,relDrop(q)),list,(r.waits||[]).length?`<div class="waits">${r.waits.map(one).join('')}</div>`:'');
}
const releaseCard=(q,list)=>card(releaseRow(q,list)+rowMenu(q,list)+rowGrip(q,list),'',`data-k="task:${esc(q.id)}"`);
/* F131: the auto release's count, which is no open task, dimmed; F195c: in the Queue */
const nextReleaseRow=r=>`<div class="row"><div class="grow"><b class="ell">${esc(r.title||'Next release')}</b><span class="small">${esc((r.id?r.id+' · ':'')+(r.words||''))}</span></div></div>`;
const nextReleaseCard=r=>card(nextReleaseRow(r)+rowMenu(r)+rowGrip(r),'relph','data-k="rel:next"');
const queueCard=q=>q.removed?removedCard(q):typeof partCard==='function'&&(q.partOf||partsOf(q).length)?partCard(q):q.placeholder?nextReleaseCard(q):q.release?releaseCard(q):planCard(q);
function parkedCard(q,list='parked'){  // B118: a parked task: Unpark (plan edit ID --pri normal) and the usual chat about it
  return card(taskRow(q,q.title||q.id,'',list)+taskBtns(q),'',`data-k="task:${esc(q.id)}"`);
}
function shelvedCard(q,list='parked'){  // F184: a shelved task: what it waits on the person for, Bring back (plan unshelve), Drop and the usual chat
  return card(`${taskRow(q,q.title||q.id,'',list)}${q.ask?`<span class="askdo" data-k="askdo:${esc(q.id)}">${esc(q.ask)}</span>`:''}
    ${taskBtns(q)}`,'',`data-k="task:${esc(q.id)}"`);
}
/* F197b: a concept with a Needs you item draws as that item's Home card (same buttons, same posted actions), with its New/Updated badge */
function conceptNeedCard(c){
  const ns=S.snap.needs||[], j=ns.findIndex(n=>n.id===c.id);if(j<0)return '';
  const b=c.news_words?`<span class="small cnews" data-k="cnews:${esc(c.id)}">${esc(c.news_words)}</span>`:'';
  return card(b+needTap(ns[j],S.snap.kinds)+conceptQuestionHTML(ns[j],needBtns(ns[j],j)),'need',`data-k="concept:${esc(c.id)}"`);
}
function conceptCard(c,i){  // B219a: its one Chat is the new chat view; concept_chat, which starts a session at once, is the TUI's
  const nc=conceptNeedCard(c);if(nc)return nc;
  const os=c.options||[], acts=(c.acts||[]).filter(k=>k!=='concept_chat'), view=c.copy?tq('concept/'+encodeURIComponent(c.concept||c.id)):c.url;
  const b=x=>x.pick!=null?`<button class="btn ${x.rec?'pri':''}" data-pick="${i}" data-o="${x.pick}">${esc(x.label)}</button>`
    :x.about?`<button class="btn" data-about="concept:${i}">Chat</button>`
    :`<a class="btn" href="${esc(view)}" target="_blank" rel="noopener">View ${I.ext}</a>`;
  return card(`<div class="q">${esc(c.title||c.concept)}</div><span class="small">${taskChip(c.concept||c.id)}${os.length?` · ${os.length} options${os.some(o=>o.rec)?` · recommends ${esc(optionName(os.find(o=>o.rec)))}`:''}`:''}${c.page&&c.waits?' · also waits in Needs you':''}</span>
    <div class="btns">${conceptButtons(c).map(b).join('')}${actBtns(acts,c.id)}</div>${actSure(acts,c.id)}`,'',`data-k="concept:${esc(c.id)}"`);
}
function box(ph,foot){
  const a=S.atts[boxKey()]||[], shownNow=shownSession(), real=!!S.thread&&!isNew(S.thread), busyNow=!!shownNow&&(real?sessWorks(shownNow):busy(shownNow));
  return `<form class="box" data-form>
    ${a.length?`<div class="atts">${a.map((f,i)=>`<span class="att ${f.path?'':f.err?'err':'up'}" title="${esc(f.err||f.path||'uploading…')}">${f.thumb?`<img src="${f.thumb}" alt="">`:`<span class="fi">${I.file}</span>`}<span class="nm">${esc(f.name)}</span><button type="button" class="x" data-unatt="${i}" aria-label="Remove">✕</button></span>`).join('')}</div>`:''}
    <div class="slash" data-slash role="listbox" aria-label="Commands" hidden></div>
    <div class="inrow"><span class="pr" aria-hidden="true">&gt;</span><textarea rows="1" data-in${enterHint()} autocorrect="on" autocapitalize="sentences" spellcheck="true" autocomplete="on" placeholder="${esc(ph)}" aria-label="Message"></textarea></div>
    <div class="boxrow"><button type="button" class="tool" data-clip aria-label="Attach pictures or files" title="Attach pictures or files">${I.clip}</button>${S.view==='talk'&&!S.thread?`<button type="button" class="tool spkbox" id="spkbox" data-spk hidden aria-label="Stop speaking" title="Stop speaking">${I.stop}</button>`+(micWhy()?'':`<button type="button" class="tool" data-talkmode="mic" aria-label="Talk instead" title="Talk instead">${I.talk}</button>`):S.view==='home'&&!S.thread?'':dictButton(dictWhy(),!!DK.rec,I.talk)}${S.thread&&!isNew(S.thread)?`<button type="button" class="tool keyb" data-feedkeys aria-expanded="${keysShown()}" aria-label="Keys for the session" title="Keys for the session">${I.keys}</button>`:''}${real&&!modelOf(S.thread)?'<button type="button" class="tool" data-slashopen aria-label="Commands" title="Commands">/</button>':''}${real&&busyNow?'':`<span class="to">${esc(isNew(S.thread)?'to a new chat':S.thread?S.thread:S.view==='talk'?'to Talk':'to a new chat')}</span>`}${real&&busyNow?`<button type="button" class="act halt" data-halt="${esc(shownNow)}">${I.stop}Stop</button>`:busyNow?`<button type="button" class="send stop" data-stop="${esc(shownNow)}" aria-label="Interrupt">${I.stop}</button>`:''}<button class="send" data-send aria-label="Send" title="Send">${I.send}</button></div></form>${foot?`<div class="foot">${foot}</div>`:''}`;
}
/* B177: a chat with a transcript that the run no longer lists (one just started is not listed yet: its message waits) */
const ended=n=>!!(S.snap.at&&S.feeds[n]&&S.feeds[n].ok&&!sessionOf(n)&&!(S.sent[n]&&(S.sent[n].pending||[]).length));
