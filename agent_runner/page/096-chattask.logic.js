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
/* the card: the popup bar (F585: popupBar, 'Tasks' and the count; its ✕ is data-tgone) whose tap minimizes it (data-tmin) or, minimized,
   shows it again (data-tshow); under it each task a row (its kind chip, title and Plan words) whose tap opens it in the
   Plan queue (data-taskgo). `kinds`, `sessions`: the snapshot's */
/* F584b: a row's tap opens the task in place (openTask on the list 'chat'); `open`, the open one, is Work's details card
   (planCard), whose head folds it again */
function chatTaskHTML(n,rows,min,kinds,sessions,open){
  const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const svg=d=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
  if(!rows||!rows.length)return '';
  const chip=id=>typeof kindChip==='function'?kindChip(id,kinds):`<span class="kchip">${e(id)}</span>`;
  const head=popupBar({id:n,title:'<b>Tasks</b>',count:`<span class="small">${rows.length}</span>`,min,what:'tasks',hide:'data-tmin',show:'data-tshow',close:'data-tgone',row:['data-tmin','data-tshow']});
  if(min)return `<div class="card tcard tmin" role="group" aria-label="Tasks, minimized" data-k="chattask:${e(n)}" data-v="min">${head}</div>`;
  return `<div class="card tcard" role="group" aria-label="Tasks" data-k="chattask:${e(n)}" data-v="${e(rows.map(q=>q.id).join(' '))}">${head}${rows.map(q=>open===q.id&&typeof planCard==='function'?planCard(q,'chat'):`<div class="row"><button type="button" class="tgo" data-task="${e(q.id)}" data-list="chat" aria-expanded="false" aria-label="Show ${e(q.id)}">${chip(q.id)}<span class="grow"><b class="ell">${e(q.title||q.id)}</b><span class="small ell">${e(typeof planWords==='function'?planWords(q,sessions):'')}</span></span>${svg('M9 6l6 6-6 6')}</button></div>`).join('')}</div>`;
}
/* F585: a card closed with ✕ (`gone`: the tasks it showed then, chatTaskSig's) stays closed until its tasks change */
const chatTaskSig=rows=>(rows||[]).map(q=>q.id).join(' ');
const chatTaskGone=(gone,rows)=>!!gone&&gone===chatTaskSig(rows);
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{chatTaskRows,chatTaskHTML,chatTaskMinNow,chatTaskSig,chatTaskGone,TASK_CARD_MAX,TASK_CARD_AUTO});
