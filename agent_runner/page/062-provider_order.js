/* F891: [models] order as a list to move up and down: every provider, the ordered ones first; one with no login is
   greyed with its Log in, and skipped by the run. Each move is a draft change of models.order, saved with Save. */
function orderList(k,side){
  const r=settingValue(k,settingNow(k,side,true)), order=Array.isArray(r.v)?r.v:[];
  const ps=loginsNow(S.set,S.logins).filter(p=>p.state!=='unchecked'||p.name==='claude');
  const names=[...order.filter(n=>ps.some(p=>p.name===n)),...ps.map(p=>p.name).filter(n=>!order.includes(n))];
  return names.map(n=>ps.find(p=>p.name===n));
}
function orderField(k,side){
  const ps=orderList(k,side), last=ps.length-1;
  return `<div class="setorder" role="list" aria-label="${esc(k.name)}, ${PLACE[side]}">${ps.map((p,i)=>{const off=p.state==='out';
    return `<div class="row setlogin" role="listitem" style="${off?'opacity:.55':''}"><div class="grow small"><b>${i+1}. ${esc(p.name)}</b>${off?' · not logged in, skipped':''}</div>${off?loginBtn(p):''}<span class="step"><button class="btn" data-ordermove="-1" data-name="${esc(p.name)}" data-side="${side}" aria-label="Move ${esc(p.name)} up" ${i===0?'disabled':''}>↑</button><button class="btn" data-ordermove="1" data-name="${esc(p.name)}" data-side="${side}" aria-label="Move ${esc(p.name)} down" ${i===last?'disabled':''}>↓</button></span></div>`}).join('')}</div>`;
}
function orderMove(name,by,side){
  const k=settingOf('models.order');if(!k)return;
  side=side||setTab();const ns=orderList(k,side).map(p=>p.name), i=ns.indexOf(name), j=i+by;
  if(i<0||j<0||j>=ns.length)return;
  [ns[i],ns[j]]=[ns[j],ns[i]];
  S.f[setField('models.order',side)]=ns.join('\n');
  draftSet('models.order',side,{text:S.f[setField('models.order',side)]});render(true);
}
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-ordermove]');
  if(b){e.preventDefault();orderMove(b.dataset.name,Number(b.dataset.ordermove),b.dataset.side)}});
