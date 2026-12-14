/* F655 (concept K40, option C): the daily Needs you digest (snapshot `needs_digest`, digest.py): one card at the top of
   Needs you with the day's line, Take all recommended (only when an item has one) and Close (until tomorrow's) */
function digestCard(){
  const d=S.snap&&digestShown(S.snap.needs_digest,S.snap.needs);if(!d)return'';  // B1049
  const n=(d.recs||[]).length;
  const take=n?`<button class="btn pri" data-digest="take">Take all recommended</button>`:'';
  return card(`<b>${esc(d.line)}</b>${n?`<div class="small">${(d.recs||[]).map(r=>esc(`${r.ask||r.id}: ${r.value}`)).join('<br>')}</div>`:''}<div class="btns">${take}<button class="btn" data-digest="close">Close</button></div>`,'need digest','data-k="digest"');
}
async function digestPress(b){
  b.disabled=true;
  const j=await act(b.dataset.digest==='take'?'digest_take':'digest_close',{});
  if(j&&j.ok){if(j.out)toast(j.out);if(S.snap)delete S.snap.needs_digest;if(typeof snapNow==='function')snapNow();render(true)}
  else b.disabled=false;
}
document.addEventListener('click',function(e){const b=e.target.closest('[data-digest]');if(b&&!b.disabled)digestPress(b)});
