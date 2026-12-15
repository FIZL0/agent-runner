/* The code of a change waiting for approval, in a large window over the page: its files beside (on a phone, behind a button) its
   numbered lines, the change before and after it, and Approve. It is a modal dialog of its own in .app, outside what a
   refresh draws, so reading is never moved. A change whose diff the snapshot does not carry (`changes[].diff`) has the
   run's own Review page there instead, which holds every diff of its pitch */
const REV={list:[],at:0,done:new Set(),files:[],wrap:false}, REV_WRAP='ar-review-wrap';
const REV_MAX='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>';
const revBox=()=>document.getElementById('revpage');
const revPageOf=n=>n.frame||(n.copy?'concept/'+encodeURIComponent(n.id):'');
/* on the Review tab, under a change: its files, each a press into the code there */
const REV_SHOWN=4;
function revPeek(x){
  if(!x.diff)return '';
  const fs=revFiles(x.diff);if(!fs.length)return '';
  const go=i=>`data-revcode="${esc(x.key)}" data-revat="${i}"`, more=fs.length-REV_SHOWN;
  return `<div class="revlist">${revListHTML(fs.slice(0,REV_SHOWN),go)}${more>0?`<button class="revfile" ${go(REV_SHOWN)}><span class="small">${more} more file${more===1?'':'s'}</span></button>`:''}</div>`;
}
const revOpenBtn=x=>x.diff?`<button class="btn" data-revcode="${esc(x.key)}">${REV_MAX}See the code</button>`:'';
const revPageBtn=n=>!(n.changes||[]).some(x=>x.diff)&&revPageOf(n)?`<button class="btn" data-revpage="${esc(n.id)}">${REV_MAX}See the code</button>`:'';
function revShow(label,inner){
  revGone();
  const d=document.createElement('dialog');d.id='revpage';d.className='cfpage revpage';d.setAttribute('aria-label',label);
  d.innerHTML=`<div class="cfback" data-revclose aria-hidden="true"></div><div class="cfbox revbox">${inner}</div>`;
  d.addEventListener('cancel',e=>{e.preventDefault();revClose()});
  d.addEventListener('keydown',e=>e.stopPropagation());  // the page's own keys wait while it is open
  document.querySelector('.app').append(d);d.showModal();popFrom(d.querySelector('.cfbox'));
}
function revGone(){const d=revBox();if(!d)return;if(d.open)d.close();d.remove()}
/* it goes as it came, backwards: the window shrinks toward the press that opened it and the page behind lights up. A
   close on the way in goes back from where it is */
function revClose(){
  const d=revBox();if(!d||d.dataset.going)return;
  const box=d.querySelector('.cfbox'), back=d.querySelector('.cfback'), now=getComputedStyle(box), from={opacity:now.opacity,transform:now.transform}, dim=getComputedStyle(back).opacity;
  const o={ease:'--ease',dur:'--dur-slow',fill:'forwards'}, a=moAnim(box,[from,{opacity:0,transform:'scale(.92)'}],o);
  if(!a)return revGone();
  d.dataset.going='1';moAnim(back,[{opacity:dim},{opacity:0}],o);
  a.onfinish=a.oncancel=()=>{if(revBox()===d)revGone()};
}
const revX='<button class="icon" data-revclose aria-label="Close the code" title="Close">'+I.x+'</button>';
function revHTML(){
  const {n,x}=REV.list[REV.at], fs=REV.files, many=REV.list.length>1, done=REV.done.has(x.key);
  const step=(d,w)=>`<button class="icon${d<0?'':' next'}" data-revstep="${d}" aria-label="${w} change" title="${w} change"${REV.list[REV.at+d]?'':' disabled'}>${I.back}</button>`;
  return `<div class="revhead"><div class="grow"><b class="ell">${esc(x.title||x.id)}</b><span class="small ell">${esc(x.id)} · ${revCount(fs)} ${revNums(revSum(fs))}</span></div>${revX}</div>
    <div class="revbar"><button class="btn revtoggle" data-revlist aria-expanded="false">${I.file}${revCount(fs)}</button><button class="btn" data-revwrap aria-pressed="${REV.wrap}">Wrap lines</button><span class="grow"></span>${many?`${step(-1,'Previous')}<span class="small">${REV.at+1} of ${REV.list.length}</span>${step(1,'Next')}`:''}</div>
    <div class="revmain"><nav class="revfiles" aria-label="Changed files">${revListHTML(fs,i=>`data-revgo="${i}"`)}</nav><div class="revdiff${REV.wrap?' wrap':''}" tabindex="0" autofocus role="region" aria-label="The changed lines">${x.why?`<p class="revwhy">${esc(x.why)}</p>`:''}${revDiffHTML(fs)}</div></div>
    <div class="revfoot"><span class="small grow">${done?'Approved.':esc(x.held||'Approve sends this change out.')}</span>${done||!x.key?'':`<button class="btn pri" data-revapprove="${esc(n.id)}" data-keys="${esc(x.key)}">${I.check}Approve</button>`}</div>`;
}
function revMark(){  // the file being read, in the list
  const d=revBox(), box=d&&d.querySelector('.revdiff');if(!box)return;
  let at=0;for(const s of box.querySelectorAll('.revsec'))if(s.offsetTop<=box.scrollTop+40)at=+s.dataset.revsec;
  if(box.scrollTop+box.clientHeight>=box.scrollHeight-1)at=Math.max(at,REV.went||0);  // a short last file cannot reach the top
  for(const b of d.querySelectorAll('[data-revgo]'))if(+b.dataset.revgo===at)b.setAttribute('aria-current','true');else b.removeAttribute('aria-current');
}
function revGo(i){
  const d=revBox(), box=d.querySelector('.revdiff'), s=box.querySelector(`[data-revsec="${i}"]`);if(!s)return;
  REV.went=i;box.scrollTop=i?s.offsetTop:0;revList(false);revMark();
}
function revList(on){const d=revBox();d.querySelector('.revfiles').classList.toggle('on',on);d.querySelector('.revtoggle').setAttribute('aria-expanded',String(on))}
function revDraw(at,file){
  REV.at=at;REV.went=null;REV.files=revFiles(REV.list[at].x.diff);
  const d=revBox(), box=d.querySelector('.revbox');box.innerHTML=revHTML();
  const diff=box.querySelector('.revdiff');diff.addEventListener('scroll',revMark,{passive:true});
  if(d.open)diff.focus({preventScroll:true});
  if(file)revGo(file);else revMark();
}
function revOpen(key,file){
  REV.list=reviewRows().flatMap(n=>(n.changes||[]).filter(x=>x.diff).map(x=>({n,x})));REV.done=new Set();
  const at=REV.list.findIndex(r=>r.x.key===key);if(at<0)return;
  const kept=store.get(REV_WRAP);REV.wrap=kept?kept==='1':document.querySelector('.app').clientWidth<760;
  revShow('The code of '+(REV.list[at].x.title||REV.list[at].x.id),'');revDraw(at,file);
}
function revPage(n){
  revShow('The Review page of '+n.id,`<div class="revhead"><b class="grow ell">${esc((n.changes||[]).map(x=>x.title||x.id).join(' · ')||n.id)}</b>${revX}</div><iframe src="${esc(tq(revPageOf(n)))}" sandbox="allow-scripts" referrerpolicy="no-referrer" title="The Review page of ${esc(n.id)}"></iframe>`);
}
document.addEventListener('click',e=>{
  const q=s=>e.target.closest(s);let x;
  if((x=q('[data-revcode],[data-revpage]'))){
    const r=x.getBoundingClientRect();POP_AT={x:e.detail?e.clientX:r.left+r.width/2,y:e.detail?e.clientY:r.top+r.height/2};
    if(x.dataset.revcode)revOpen(x.dataset.revcode,+x.dataset.revat||0);
    else{const n=reviewRows().find(n=>n.id===x.dataset.revpage);if(n)revPage(n)}
    return}
  if(!q('#revpage')||revBox().dataset.going)return;
  if(q('[data-revclose]'))revClose();
  else if((x=q('[data-revgo]')))revGo(+x.dataset.revgo);
  else if((x=q('[data-revstep]')))revDraw(REV.at+ +x.dataset.revstep);
  else if((x=q('[data-revlist]')))revList(x.getAttribute('aria-expanded')!=='true');
  else if((x=q('[data-revwrap]'))){REV.wrap=!REV.wrap;store.set(REV_WRAP,REV.wrap?'1':'0');x.setAttribute('aria-pressed',String(REV.wrap));revBox().querySelector('.revdiff').classList.toggle('wrap',REV.wrap)}
  else if((x=q('[data-revapprove]'))){  // 155-review.js sends it; here the next change that waits comes up, or it closes
    REV.done.add(x.dataset.keys);
    const left=REV.list.map((r,i)=>i).filter(i=>!REV.done.has(REV.list[i].x.key));
    if(left.length)revDraw(left.find(i=>i>REV.at)??left[0]);else revClose();
  }
});
