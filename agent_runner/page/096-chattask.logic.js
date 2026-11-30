/* F450: a chat's task card: the tasks of the Plan queue (`rows`: its rows, then the shelved ones) that the chat is about or
   queued (`about`: /live's, in its order), each once, at most TASK_CARD_MAX */
const TASK_CARD_MAX=8;  // B927: a chat's later tasks (one held, one after it) were cut off at 3; the − keeps it small
function chatTaskRows(about,rows){
  const by=new Map();for(const q of rows||[])if(q&&q.id&&!by.has(q.id))by.set(q.id,q);
  return [...new Set(about||[])].filter(id=>by.has(id)).slice(0,TASK_CARD_MAX).map(id=>by.get(id));
}
/* F584a: the card minimizes by itself TASK_CARD_AUTO ms after it first showed (`seen`), unless the person opened it (`opened`);
   `stored`: minimized by hand */
const TASK_CARD_AUTO=4000;
function chatTaskMinNow(stored,opened,seen,now){
  if(stored)return true;
  if(opened||!seen)return false;
  return now-seen>=TASK_CARD_AUTO;
}
/* the card: a header ('Tasks' and the count, like the question card's) whose tap minimizes it (data-tmin) or, minimized,
   shows it again (data-tshow); under it each task a row (its kind chip, title and Plan words) whose tap opens it in the
   Plan queue (data-taskgo). `kinds`, `sessions`: the snapshot's */
function chatTaskHTML(n,rows,min,kinds,sessions){
  const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const svg=d=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
  if(!rows||!rows.length)return '';
  const chip=id=>typeof kindChip==='function'?kindChip(id,kinds):`<span class="kchip">${e(id)}</span>`;
  const head=`<button type="button" class="thead" ${min?'data-tshow':'data-tmin'}="${e(n)}" aria-expanded="${min?'false':'true'}" aria-label="${min?'Show tasks':'Minimize tasks'}" title="${min?'Show tasks':'Minimize tasks'}"><b>Tasks</b><span class="small">${rows.length}</span><span class="grow"></span><span class="icon">${svg(min?'M6 15l6-6 6 6':'M5 12h14')}</span></button>`;
  if(min)return `<div class="card tcard tmin" role="group" aria-label="Tasks, minimized" data-k="chattask:${e(n)}" data-v="min">${head}</div>`;
  return `<div class="card tcard" role="group" aria-label="Tasks" data-k="chattask:${e(n)}" data-v="${e(rows.map(q=>q.id).join(' '))}">${head}${rows.map(q=>`<div class="row"><button type="button" class="tgo" data-taskgo="${e(q.id)}" aria-label="Open ${e(q.id)} in the Plan queue">${chip(q.id)}<span class="grow"><b class="ell">${e(q.title||q.id)}</b><span class="small ell">${e(typeof planWords==='function'?planWords(q,sessions):'')}</span></span>${svg('M9 6l6 6-6 6')}</button></div>`).join('')}</div>`;
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{chatTaskRows,chatTaskHTML,chatTaskMinNow,TASK_CARD_MAX,TASK_CARD_AUTO});
