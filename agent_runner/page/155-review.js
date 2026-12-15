/* --- F733d: the Review tab: the changes waiting for approval, like a pull request inbox -----------------------------
   The snapshot's `review` holds the pitches' rows taken off Needs you (ui_model_need.review_split), each with the
   changes it shows (`changes`: id, key, short title, held words) and their `keys`. Needs you keeps one line, "N
   changes to review", that opens this view. Approve (one change) and Approve all send the keys this view showed
   (review_approve), so a change that joined since stays waiting (F733e). Not this…, Ask… and Open are the pitch
   card's own buttons (needBtns): their index is the row's place after the needs (needAt). */
const reviewRows=()=>S.snap.review||[];
I.review=I.review||ic('<path d="M4 4h16v12H4z"/><path d="M8 20h8M12 16v4"/><path d="M9 10l2 2 4-4"/>');  // a screen with a tick
const reviewCount=()=>((S.snap||{}).needs_review||{}).count||0;
const needAt=i=>(S.snap.needs||[]).concat(reviewRows())[i];
function reviewLine(){
  const r=(S.snap||{}).needs_review;if(!r||!r.count)return '';
  return card(`<button class="fold sumrow" data-view="review" data-k="reviewline" data-v="${esc(r.line)}"><span class="grow ell"><b>${esc(r.line)}</b></span><span class="small">Review</span><span class="chev">${I.chev}</span></button>`,'sums','data-k="reviewcard"');
}
function reviewEntry(n,j){
  const i=(S.snap.needs||[]).length+j, xs=n.changes||[];
  const one=x=>`<div class="srow reviewchg" data-k="rev:${esc(x.key||x.id)}"><div class="grow"><b>${esc(x.title||x.id)}</b><div class="small">${esc(x.id)}${x.held?` · ${esc(x.held)}`:''}</div>${x.why?`<div class="small">${esc(x.why)}</div>`:''}</div>${revPeek(x)}<div class="btns">${revOpenBtn(x)}${x.key?`<button class="btn${xs.length>1?'':' pri'}" data-revapprove="${esc(n.id)}" data-keys="${esc(x.key)}">${I.check}Approve</button>`:''}</div></div>`;
  const all=xs.length>1?`<button class="btn pri" data-revapprove="${esc(n.id)}" data-keys="${esc((n.keys||[]).join(' '))}">${I.check}Approve all ${xs.length}</button>`:'';
  const rest={...n,acts:(n.acts||[]).filter(k=>!isAnswer(k))};  // Approve is this view's own, with the keys
  return card(`<div class="small">${esc(n.age?`${n.age} · `:'')}${xs.length} change${xs.length===1?'':'s'} ready to push</div>${xs.map(one).join('')}${all||revPageBtn(n)?`<div class="btns revall">${revPageBtn(n)}${all}</div>`:''}${needBtns(rest,i)}`,'need review',`data-k="review:${esc(n.id)}"`);
}
function reviewHTML(){
  const rs=reviewRows(), n=reviewCount();
  return `<div class="col"><div class="sec"><span>Review</span>${n?` · <span data-k="n:review" data-v="${n}">${n}</span>`:''}<span class="ln"></span></div>${typeof labReviewNote==='function'?labReviewNote():''}${rs.length?rs.map(reviewEntry).join(''):emptyCard('No change waits for your approval.')}</div>`;
}
document.addEventListener('click',function(e){
  const b=e.target.closest('[data-revapprove]');if(!b||b.disabled)return;
  const keys=String(b.dataset.keys||'').split(' ').filter(Boolean);if(!keys.length)return;
  b.disabled=true;
  outbox('review_approve',{pid:b.dataset.revapprove,keys},{say:`${b.dataset.revapprove} · Approve ${keys.length===1?keys[0].split('@')[0]:'all'}`});
});
