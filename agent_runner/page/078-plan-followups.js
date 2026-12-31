/* F875: the Follow-ups list (the snapshot's `followups`): the low follow-ups held by [run] followups = "ask", one
   collapsed list on Plan (never separate Needs you items). Each row: Start (to normal) and Drop; the head: Start all.
   FU.sure: the row asked "drop it?", FU.busy: an action under way, FU.gone: {id: time sent}, hidden until the snapshot has it */
const FU={sure:'',busy:'',gone:{}};
function followupRows(){
  const now=Date.now();
  for(const id of Object.keys(FU.gone))if(now-FU.gone[id]>=20000)delete FU.gone[id];
  return (S.snap.followups||[]).filter(r=>!FU.gone[r.id]);
}
function followupRow(r){
  const id=esc(r.id), busy=FU.busy===r.id?' busy':'';
  const sure=FU.sure===r.id?sureHTML(`Drop ${r.id}? It will not run.`,'drop it',`data-fu="${id}" data-how="drop"`):'';
  const btns=FU.sure===r.id?'':`<div class="btns"><button class="btn${busy}" data-fu="${id}" data-how="start">${I.play}Start</button><button class="btn" data-fu="${id}" data-how="ask">Drop</button></div>`;
  return `<div class="furow" data-k="fu:${id}"><div class="row">${taskChip(r.id)}<span class="grow"><b class="ell">${esc(r.title||r.id)}</b></span></div>${btns}${sure}</div>`;
}
/* the list's card; '' with none held */
function followupsCard(rows=followupRows()){
  if(!rows.length)return '';
  const all=rows.length>1?`<div class="btns"><button class="btn acc${FU.busy==='*'?' busy':''}" data-fu="*" data-how="all">${I.play}Start all</button></div>`:'';
  return card(`<div class="small">Small follow-ups wait here for you to start them.</div>${all}${rows.map(followupRow).join('')}`,'fu','data-k="followups"');
}
async function followupAct(key,ids,name,args){
  FU.busy=key;render(true);
  const j=await act(name,args);
  FU.busy='';if(j&&j.ok){for(const id of ids)FU.gone[id]=Date.now();FU.sure=''}
  render(true);
  if(j&&j.ok)toast(name==='drop'?`${ids[0]} dropped`:ids.length>1?`${ids.length} follow-ups queued`:`${ids[0]} queued`);
}
document.addEventListener('click',e=>{
  const b=e.target.closest('[data-fu]');if(!b||FU.busy)return;
  const id=b.dataset.fu, how=b.dataset.how;
  if(how==='ask'){FU.sure=id;render(true);return}
  if(how==='start')return followupAct(id,[id],'followup_start',{tid:id});
  if(how==='all'){const ids=followupRows().map(r=>r.id);return followupAct('*',ids,'followups_start',{ids})}
  if(how==='drop')return followupAct(id,[id],'drop',{tid:id,why:'not wanted: dropped from the Follow-ups list in the run app'});
});
document.addEventListener('click',e=>{if(FU.sure&&e.target.closest('[data-k^="fu:"] [data-unsure]')){FU.sure='';render(true)}});
