/* F821: the mini run page, the tray icon's popup (`agent-runner tray`): ?mini=1 draws only this, from the same
   snapshot and the same actions as the run page: running tasks, Needs you with its answer buttons, Pause / Slots / Stop /
   New chat, and Run page (the whole page, in the browser) */
const MINI=new URLSearchParams(location.search).get('mini')==='1';
function miniRows(snap){
  const run=(snap.sessions||[]).filter(s=>s.task&&s.state!=='idle');
  return run.map(s=>({name:s.name,text:`${s.task} ${s.title||''}`.trim(),
    when:s.state==='running'?(s.minutes==null?'':`${s.minutes}m`):String(s.state||'')}))}
function miniHTML(snap){
  const r=snap.run||{}, rows=miniRows(snap), needs=snap.needs||[];
  const head=`<div class="mhead"><b>${esc(snap.project||'agent-runner')}</b><span><span class="mdot ${esc(r.tone||'')}"></span>${esc(r.state||'Not running')}${r.say?' · '+esc(r.say):''}</span></div>`;
  const run=`<div class="msec">Running</div>`+(rows.length?rows.map(x=>`<div class="mrow"><span>${esc(x.text)}</span><span>${esc(x.when)}</span></div>`).join(''):'<div class="mnone">No task is running</div>');
  const need=needs.length?`<div class="msec">Needs you (${needs.length})</div>`+needs.slice(0,4).map((n,i)=>`<div class="mneed"><div>${esc(n.ask_short||n.ask||n.title||n.id)}</div>`+
    `<div class="macts">${(n.answers||[]).length?n.answers.slice(0,4).map((a,j)=>`<button class="btn${j===0?' acc':''}" data-need="${i}" data-mans="${j}">${esc(a.label)}</button>`).join(''):`<a class="btn" href="${esc(tq(ROOT))}" target="_blank" rel="noopener">Answer on the run page</a>`}</div></div>`).join('')+
    (needs.length>4?`<div class="mnone">${needs.length-4} more on the run page</div>`:''):'';
  const acts=`<div class="macts mfoot">`+
    `<button class="btn" data-ctl="${r.paused?'go_on':'pause'}">${r.paused?'Go on':'Pause'}</button>`+
    `<button class="btn" data-ctl="slot_remove" aria-label="One slot fewer">Slot −</button>`+
    `<button class="btn" data-ctl="slot_add" aria-label="One slot more">Slot +</button>`+
    `<button class="btn" data-ctl="${r.stopping?'stop_undo':'stop'}">${r.stopping?'Take the stop back':Date.now()-(miniDraw.sure||0)<5000?'Stop? Press again':'Stop'}</button>`+
    `<button class="btn" data-new="1">New chat</button>`+
    `<a class="btn" href="${esc(tq(ROOT))}" target="_blank" rel="noopener">Run page</a></div>`;
  return head+run+need+acts}
async function miniDraw(){
  try{const j=await (await fetch(tq('snapshot'))).json();if(!j.error){miniDraw.snap=j;setHTML($('mini'),miniHTML(j))}}catch(e){}
}
function miniClick(e){
  const b=e.target.closest('button');if(!b)return;const snap=miniDraw.snap||{};
  if(b.dataset.need!=null){const n=(snap.needs||[])[+b.dataset.need],a=n&&(n.answers||[])[+b.dataset.mans];
    if(a)act('answer',{tid:n.id,text:a.value,button:true}).then(j=>{if(j&&j.ok)toast(`Answered ${n.id}: ${a.label}`);miniDraw()});return}
  if(b.dataset.new){act('new_control',{ask:'',wait:false}).then(j=>{if(j&&j.ok)toast('New chat started: open it on the run page')});return}
  const key=b.dataset.ctl;if(!key)return;const args={key};
  if(key==='stop'){if(!(Date.now()-(miniDraw.sure||0)<5000)){miniDraw.sure=Date.now();setHTML($('mini'),miniHTML(snap));setTimeout(()=>setHTML($('mini'),miniHTML(miniDraw.snap||snap)),5100);return}
    miniDraw.sure=0;args.confirm=true}  /* asked in place: a second press within 5 s, no browser dialog */
  act('run_control',args).then(()=>miniDraw());
}
if(MINI){document.body.classList.add('mini');const m=document.createElement('div');m.id='mini';document.body.appendChild(m);
  m.addEventListener('click',miniClick);miniDraw();setInterval(miniDraw,3000)}
