/* F450: a chat's task card: the tasks of the Plan queue (`rows`: its rows, then the shelved ones) that the chat is about or
   queued (`about`: /live's, in its order), each once, at most TASK_CARD_MAX */
const TASK_CARD_MAX=8;  // B927: a chat's later tasks (one held, one after it) were cut off at 3; the − keeps it small
function chatTaskRows(about,rows){
  const by=new Map();for(const q of rows||[])if(q&&q.id&&!by.has(q.id))by.set(q.id,q);
  return [...new Set(about||[])].filter(id=>by.has(id)).slice(0,TASK_CARD_MAX).map(id=>by.get(id));
}
/* the card: each task a row (its kind chip, title and Plan words) whose tap opens it in the Plan queue (data-taskgo), and
   a − that makes it one line (`min`): the first task's title, cut, and a ^ that opens it again. `kinds`, `sessions`: the snapshot's */
function chatTaskHTML(n,rows,min,kinds,sessions){
  const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const svg=d=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
  if(!rows||!rows.length)return '';
  const chip=id=>typeof kindChip==='function'?kindChip(id,kinds):`<span class="kchip">${e(id)}</span>`;
  const more=rows.length>1?` <span class="small">+${rows.length-1}</span>`:'';
  if(min)return `<div class="card tcard tmin" role="group" aria-label="Task, minimized" data-k="chattask:${e(n)}" data-v="min"><div class="row"><button type="button" class="tgo" data-taskgo="${e(rows[0].id)}" aria-label="Open ${e(rows[0].id)} in the Plan queue">${chip(rows[0].id)}<span class="grow ell">${e(rows[0].title||rows[0].id)}</span>${more}</button><button type="button" class="icon" data-tshow="${e(n)}" aria-label="Show task" title="Show task">${svg('M6 15l6-6 6 6')}</button></div></div>`;
  return `<div class="card tcard" role="group" aria-label="${rows.length>1?'Tasks':'Task'}" data-k="chattask:${e(n)}" data-v="${e(rows.map(q=>q.id).join(' '))}">${rows.map((q,i)=>`<div class="row"><button type="button" class="tgo" data-taskgo="${e(q.id)}" aria-label="Open ${e(q.id)} in the Plan queue">${chip(q.id)}<span class="grow"><b class="ell">${e(q.title||q.id)}</b><span class="small ell">${e(typeof planWords==='function'?planWords(q,sessions):'')}</span></span>${svg('M9 6l6 6-6 6')}</button>${i?'':`<button type="button" class="icon" data-tmin="${e(n)}" aria-label="Minimize task" title="Minimize task">${svg('M5 12h14')}</button>`}</div>`).join('')}</div>`;
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{chatTaskRows,chatTaskHTML,TASK_CARD_MAX});
