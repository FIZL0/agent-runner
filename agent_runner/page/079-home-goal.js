/* F606b: Home's Goals section: the Goal button starts a goal from its text (goal_new), and each open goal is listed
   with its tasks (goal_list, asked again at most every GL_MS while Home is drawn).
   GL.list: the open goals (null until first read), GL.open: the text box shown, GL.busy: a start under way */
const GL={list:null,at:0,open:false,busy:false,text:''};
const GL_MS=30000;
async function goalLoad(){
  GL.at=Date.now();
  try{const r=await fetch(tq('act'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'goal_list',args:{}})});
    const j=await r.json();if(j&&j.ok){GL.list=j.goals||[];render(true)}}catch(e){}
}
function goalRow(g){
  const ts=(g.tasks||[]).map(t=>`<div class="lrow">${taskChip(t.id)}<span class="grow ell">${esc(t.title||t.id)}</span></div>`).join('');
  return `<div class="goalrow" data-k="goal:${esc(g.id)}"><b>${esc(g.text)}</b>${ts||'<div class="small">No tasks yet</div>'}</div>`;
}
/* the section: head, the Goal button (or its text box), the open goals */
function goalHTML(){
  if(Date.now()-GL.at>GL_MS)goalLoad();
  const gs=GL.list||[];
  const form=GL.open?card(`<label class="small" for="goaltext">What should be true when it is done?</label><textarea id="goaltext" rows="3" data-goaltext>${esc(GL.text)}</textarea>
    <div class="btns"><button class="btn acc${GL.busy?' busy':''}" data-goal="start">Start goal</button><button class="btn" data-goal="close">Cancel</button></div>`,'','data-k="goalform"')
    :`<div class="btns"><button class="btn" data-goal="open">${I.plus}Goal</button></div>`;
  return `<div class="sec">Goals${gs.length?` · ${gs.length}`:''}<span class="ln"></span></div>${form}${gs.length?card(gs.map(goalRow).join(''),'','data-k="goals"'):''}`;
}
/* named handlers, not the page's usual inline `addEventListener('click',async e=>{` form: tests cut the page at that text */
const goalInput=e=>{if(e.target.matches&&e.target.matches('[data-goaltext]'))GL.text=e.target.value};
document.addEventListener("input",goalInput);
document.addEventListener("click",e=>goalClick(e));
async function goalClick(e){
  const b=e.target.closest('[data-goal]');if(!b||GL.busy)return;
  const how=b.dataset.goal;
  if(how==='open'){GL.open=true;render(true);const t=document.querySelector('[data-goaltext]');if(t)t.focus();return}
  if(how==='close'){GL.open=false;render(true);return}
  if(how==='start'){
    if(!GL.text.trim()){toast('Say what the goal is',true);return}
    GL.busy=true;render(true);
    const j=await act('goal_new',{text:GL.text});
    GL.busy=false;
    if(j&&j.ok){GL.open=false;GL.text='';toast(j.out||'Goal started');goalLoad()}
    render(true);
  }
}
