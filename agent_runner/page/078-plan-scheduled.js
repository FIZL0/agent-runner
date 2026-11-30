/* F595: the Scheduled list (the snapshot's `scheduled`, until_watch.scheduled): the tasks that wait for a date, soonest
   first, on Home and on Plan. Each row: its title and plain date, and Start now, Change date and Drop.
   SC.open: the row whose date picker is open, SC.sure: the row asked "drop it?", SC.busy: the row whose action is under way,
   SC.gone: {id: what was sent}, drawn at once until the snapshot has it (a refused one comes back) */
const SC={open:'',sure:'',busy:'',gone:{}};
const SC_MS=20000;
/* the rows, with what was sent taken in */
function scheduledRows(){
  const now=Date.now();
  for(const id of Object.keys(SC.gone))if(now-SC.gone[id].at>=SC_MS)delete SC.gone[id];
  return (S.snap.scheduled||[]).filter(r=>{const g=SC.gone[r.id];if(!g)return true;if(g.date&&g.date===r.date){delete SC.gone[r.id];return true}return false})
    .sort((a,b)=>String(a.date).localeCompare(String(b.date))||String(a.id).localeCompare(String(b.id)));  // soonest first, as until_watch.scheduled()
}
/* today on this device's clock, YYYY-MM-DD */
const schedToday=()=>{const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`};
function scheduledRow(r){
  const id=esc(r.id), busy=SC.busy===r.id?' busy':'';
  const date=SC.open===r.id?`<div class="schedpick"><label class="small" for="sched-${id}">New date</label><input type="date" id="sched-${id}" data-scheddate="${id}" value="${esc(r.date)}" min="${schedToday()}"><div class="btns"><button class="btn acc${busy}" data-sched="${id}" data-how="save">Save</button><button class="btn" data-sched="${id}" data-how="close">Cancel</button></div></div>`:'';
  const sure=SC.sure===r.id?sureHTML(`Drop ${r.id}? It will not run.`,'drop it',`data-sched="${id}" data-how="drop"`):'';
  const btns=SC.open===r.id||SC.sure===r.id?'':`<div class="btns"><button class="btn${busy}" data-sched="${id}" data-how="start">${I.play}Start now</button><button class="btn" data-sched="${id}" data-how="open" aria-expanded="false">Change date</button><button class="btn" data-sched="${id}" data-how="ask">Drop</button></div>`;
  return `<div class="schedrow" data-k="sched:${id}" data-v="${esc(r.date)}"><div class="row">${taskChip(r.id)}<span class="grow"><b class="ell">${esc(r.title||r.id)}</b><span class="small" data-k="schedwhen:${id}">${esc(r.when||r.date)}</span></span></div>${btns}${date}${sure}</div>`;
}
/* the list's card; '' with nothing scheduled */
function scheduledCard(rows=scheduledRows()){return rows.length?card(rows.map(scheduledRow).join(''),'sched','data-k="scheduled"'):''}
/* Home's section: a head and the card; '' with nothing scheduled */
function scheduledHTML(){const rows=scheduledRows();return rows.length?`<div class="sec">Scheduled · ${rows.length}<span class="ln"></span></div>${scheduledCard(rows)}`:''}
async function scheduledAct(id,name,args,gone){
  SC.busy=id;render(true);
  const j=await act(name,args);
  SC.busy='';if(j&&j.ok){SC.gone[id]={...gone,at:Date.now()};SC.open=SC.sure=''}
  render(true);
  if(j&&j.ok)toast(gone.date?`${id} now waits for ${gone.date}`:name==='drop'?`${id} dropped`:`${id} starts at the next free slot`);
}
document.addEventListener('click',e=>{
  const b=e.target.closest('[data-sched]');if(!b||SC.busy)return;
  const id=b.dataset.sched, how=b.dataset.how;
  if(how==='open'){SC.open=id;SC.sure='';render(true);const i=document.querySelector(`[data-scheddate="${id}"]`);if(i)i.focus();return}
  if(how==='close'){SC.open='';render(true);return}
  if(how==='ask'){SC.sure=id;SC.open='';render(true);return}
  if(how==='start')return scheduledAct(id,'scheduled_start',{tid:id},{});
  if(how==='drop')return scheduledAct(id,'drop',{tid:id,why:'not wanted: dropped from the Scheduled list in the run app'},{});
  if(how==='save'){const i=document.querySelector(`[data-scheddate="${id}"]`), d=i&&i.value;
    if(!d){toast('Pick a date first',true);return}
    return scheduledAct(id,'scheduled_date',{tid:id,date:d},{date:d})}
});
/* No beside "drop it?" closes the ask (data-unsure is the shared one; this keeps the row's own state right) */
document.addEventListener('click',e=>{if(SC.sure&&e.target.closest('[data-k^="sched:"] [data-unsure]')){SC.sure='';render(true)}});
