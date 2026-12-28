/* B1211: the messages sent to a chat that its session has not taken yet, while it works (queued): Copilot's harness draws
   none of them and the slim chat view hides the agent CLI's own, so the page shows each as a pending bubble, marked queued,
   until its words are in the chat's feed (sentStep drops it there). pending: S.sent[n].pending; sending: the texts still
   in the outbox; works: the session works */
function feedQueuedHTML(pending,sending,works){
  if(!works)return'';
  const e=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const l=[...(sending||[]),...(pending||[]).filter(p=>p&&p.state!=='failed').map(p=>p.text)].filter(t=>String(t||'').trim());
  return l.map(t=>`<div class="u pending queued">${e(t)}<div class="small">Queued: it goes in once the session is free</div></div>`).join('');
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{feedQueuedHTML});
