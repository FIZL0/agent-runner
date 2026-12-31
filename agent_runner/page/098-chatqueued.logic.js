/* B1211: the messages sent to a chat that its session has not taken yet, while it works (queued): Copilot's harness draws
   none of them and the slim chat view hides the agent CLI's own, so the page shows each as a pending bubble, marked queued,
   until its words are in the chat's feed (sentStep drops it there). pending: S.sent[n].pending; sending: the texts still
   in the outbox; works: the session works; left (B1283): how many messages the session itself says are still queued in
   it, read after the last one was sent (null: not known): the oldest go in first, so only the newest `left` stay, and
   none once it has taken them all, even before the feed has the words */
function feedQueuedHTML(pending,sending,works,left){
  if(!works)return'';
  const e=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  let p=(pending||[]).filter(p=>p&&p.state!=='failed'&&String(p.text||'').trim()).map(p=>p.text);
  if(typeof left==='number'&&left>=0)p=left?p.slice(-left):[];
  const l=[...(sending||[]),...p].filter(t=>String(t||'').trim());
  return l.map(t=>`<div class="u pending queued">${e(t)}<div class="small">Queued: it goes in once the session is free</div></div>`).join('');
}
/* B1283: `left` for chat n: the live reading's queued count when it was read after the last message was sent */
function queuedLeft(live,liveAt,sentAt){return live&&typeof live.queued==='number'&&liveAt>(sentAt||0)?live.queued:null}
/* B1323: the agent CLI draws the messages queued to it on its own screen (one CLI shows '⎿  Queued · …' under them, and
   'Press up to edit queued messages' in its input), so the page draws no second copy of them over it */
function feedOwnQueued(lines){return(lines||[]).some(l=>/^\s*⎿\s+Queued\b/.test(l)||/Press up to edit queued messages/.test(l))}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{feedQueuedHTML,queuedLeft,feedOwnQueued});
