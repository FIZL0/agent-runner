/* FIX5: the key bar's keys per context: 1-2 word labels, ending with ? all keys */
const LAZY_BAR={
  all:[['j/k','move'],['enter','open'],['h','back'],['1-7','panel'],['?','all keys']],
  page:[['j/k','move'],['h/l','tab'],['enter','press'],['i','type'],['esc','leave'],['?','all keys']],
  typing:[['esc','stop typing']],
  insert:[['esc','normal'],['enter','send'],['↑/↓','history'],['ctrl+c','interrupt']],
  list:[['j/k','move'],['J/K','reorder'],['enter','open'],['D','delete'],['1-7','panel'],['?','all keys']],
  chat:[['i','type'],['h','back'],['j/k','scroll'],['?','all keys']],
  main:[['j/k','scroll'],['h/l','tab'],['i','type'],['1-7','panel'],['?','all keys']]};
function lazyBarContext(){
  if(LZ.page)return LZ.typing?'typing':'page';
  if(lazyInsert())return 'insert';
  if(atAll())return 'all';
  if($('side').contains(document.activeElement))return 'list';
  return S.thread?'chat':'main';
}
function keyBarDraw(){
  const el=$('keybar'), shown=document.documentElement.classList.contains('lazybar');
  el.hidden=!shown;if(!shown)return;
  /* FIX5: one line, like a TUI key bar: only the keys of where the focus is now, short labels; the ? sheet has them all */
  const c=lazyBarContext(), ks=LAZY_BAR[c];
  const h=`<b class="mode${c==='insert'||c==='typing'?' ins':''}">${c==='insert'||c==='typing'?'INSERT':c==='page'?'PAGE':'NORMAL'}</b> `+ks.map(([k,w])=>`<span><b>${esc(k)}</b> ${esc(w)}</span>`).join('');
  if(el._h!==h){el._h=h;el.innerHTML=h}
  document.documentElement.style.setProperty('--kbh',el.offsetHeight+'px');
}
SHEETS.ui=()=>{const u=uiLook();
  return `<h2>Look and layout</h2>
    <label class="it setrow"><span class="grow">Theme</span><select class="fld" data-uiset="theme">${UI_THEMES.map(([n,l])=>`<option value="${n}" ${u.theme===n?'selected':''}>${esc(l)}</option>`).join('')}</select></label>
    <label class="it setrow"><span class="grow">Layout<span class="small" style="display:block">Lazyrunner: the panels on the left, keys to move. A phone keeps Standard.</span></span><select class="fld" data-uiset="layout"><option value="standard" ${u.layout!=='lazy'?'selected':''}>Standard</option><option value="lazy" ${u.layout==='lazy'?'selected':''}>Lazyrunner</option></select></label>
    <label class="it setrow"><span class="grow">Show the key bar</span><input type="checkbox" role="switch" class="sw" data-uiset="keybar" ${u.keybar?'checked':''}></label>
    <div class="small">Kept in this browser.</div><div class="btns"><button class="btn" data-sheet="lazykeys">Keys…</button><button class="btn" data-closesheet>Done</button></div>`};
/* F484a: the keys sheet: the run keys come from the same run controls list as the terminal UI's */
