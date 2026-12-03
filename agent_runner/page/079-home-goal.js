/* F606b: Home's Goals section: the Goal button starts a goal from its text (goal_new), and each open goal is listed
   with its tasks (goal_list, asked again at most every GL_MS while Home is drawn).
   GL.list: the open goals (null until first read), GL.open: where the text box is shown ('home', 'work' or false), GL.busy: a start under way */
const GL={list:null,at:0,open:false,busy:false,text:''};
const GL_MS=30000;
async function goalLoad(){
  GL.at=Date.now();
  try{const r=await fetch(tq('goals'));
    const j=await r.json();if(j&&j.ok){GL.list=j.goals||[];render(true)}}catch(e){}
}
function goalRow(g){
  const ts=(g.tasks||[]).map(t=>`<div class="lrow">${taskChip(t.id)}<span class="grow ell">${esc(t.title||t.id)}</span></div>`).join('');
  return `<div class="goalrow" data-k="goal:${esc(g.id)}"><b>${esc(g.text)}</b>${ts||'<div class="small">No tasks yet</div>'}</div>`;
}
/* F621: the goal text box, shown only where + Goal was tapped (GL.open: 'home' or 'work'). No typed word is in its
   markup: data-f="goaltext" lets keepFields() keep its words, focus and caret over a redraw (a goal list read, a snapshot) */
function goalFormHTML(where){
  return GL.open===where?card(`<label class="small" for="goaltext">What should be true when it is done?</label><textarea id="goaltext" rows="3" data-f="goaltext" data-goaltext></textarea>
    <div class="btns"><button class="btn acc${GL.busy?' busy':''}" data-goal="start">Start goal</button><button class="btn" data-goal="close">Cancel</button></div>`,'','data-k="goalform"'):'';
}
/* the open goals, read again at most every GL_MS while a page that lists them is drawn (Home, Work's Goals section) */
function goalRows(){if(Date.now()-GL.at>GL_MS)goalLoad();return GL.list||[]}
/* the open goals, listed on Home after Needs you; no section with none open */
function goalHTML(){
  const gs=goalRows();
  return gs.length?`<div class="sec">Goals · ${gs.length}<span class="ln"></span></div>${card(gs.map(goalRow).join(''),'','data-k="goals"')}`:'';
}
/* named handlers, not the page's usual inline `addEventListener('click',async e=>{` form: tests cut the page at that text */
const goalInput=e=>{if(e.target.matches&&e.target.matches('[data-goaltext]'))GL.text=e.target.value};
document.addEventListener("input",goalInput);
document.addEventListener("click",e=>goalClick(e));
async function goalClick(e){
  const b=e.target.closest('[data-goal]');if(!b||GL.busy)return;
  const how=b.dataset.goal;
  if(how==='open'){GL.open=b.closest('.secadd')?'work':'home';S.f.goaltext=GL.text;render(true);const t=document.querySelector('[data-goaltext]');if(t)t.focus();return}
  if(how==='close'){GL.open=false;render(true);return}
  if(how==='start'){
    if(!GL.text.trim()){toast('Say what the goal is',true);return}
    GL.busy=true;render(true);
    const j=await act('goal_new',{text:GL.text});
    GL.busy=false;
    if(j&&j.ok){GL.open=false;GL.text='';S.f.goaltext='';toast(j.out||'Goal started');goalLoad()}
    render(true);
  }
}
