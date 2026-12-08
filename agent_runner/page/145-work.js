/* F476: the Work page (concept K25, option A): Status, Plan and History as one timeline, in the Plan view's place.
   The run bar and usage on top, then Now (what the slots work on, what merges, open pull requests), Up next (the Queue
   without the tasks Now shows), Landed, and at the bottom Parked, folded.
   One search: Plan's (open, parked and done tasks). The rows are the ones each old page drew, so they open as before */
function workNowIds(){
  const ids=new Set(mergeRows(S.snap).map(m=>m.id));
  for(const s of slots())if(s.task)ids.add(s.task);
  return ids;
}
/* the Queue's rows a Now row already shows are left out of Up next */
const workUpNext=(qs,now)=>qs.filter(q=>q.release||q.placeholder||!now.has(q.id));
/* F487 (concept K26, option A): every section folds; these start open, Parked closed */
/* F686: On hold opens too: it shows alone */
const WORK_OPEN={now:1,prs:1,upnext:1,goals:1,scheduled:1,landed:1,parked:1};
const workIsOpen=k=>{const o=(S.workOpen||{})[k];return o===undefined?!!WORK_OPEN[k]:!!o};
/* a folded section: its head is a fold, as a row's (S.workOpen[k]) */
function workFold(k,name,n,h){
  const open=workIsOpen(k);
  return `<div class="sec" id="work-${esc(k)}"><button class="fold secfold" data-workfold="${esc(k)}" aria-expanded="${open}">${esc(name)}${n?` · ${n}`:''}<span class="chev">${I.chev}</span></button><span class="ln"></span></div>${!open?'':WORK_OPEN[k]?h:foldIn('work:'+k,h)}`;  // the sections open by default draw their rows in place, not in a fold's box: going to the pick mode, a box would leave as a picture over it
}
/* F686 (concept K44, option B): Work stands for Running now, Up next and Done: one section shows at a time, picked
   with its pill; Goals has its own row. The run's bar stays on top, so Lazyrunner's run keys keep working */
const WORK_ELSEWHERE=['goals','scheduled','parked','landed'];
/* F691 (concept K46, option C): the right-hand column holds, under Goals and Watchers (workside), these sections
   (workrail): on a phone they stand under the shown section, in the one column */
const WORK_RAIL=['scheduled','landed','parked'];
/* F691: Work's row of add buttons, under the run bar; the goal and watcher text boxes open under it */
const workAddRow=()=>`<div class="chips workadds" role="group" aria-label="Add"><button class="chip" data-about="new">${I.plus}Task</button><button class="chip" data-about="newconcept">${I.plus}Concept</button><button class="chip" data-watch="open">${I.plus}Watcher</button><button class="chip" data-goal="open">${I.plus}Goal</button></div>${typeof goalFormHTML==='function'?goalFormHTML('work'):''}${typeof watcherFormHTML==='function'?watcherFormHTML():''}`;
/* B1036: on a wide screen Up next stands under Running now too (waiting tasks and all, or 'Nothing queued'), so its
   pill never leads to a list the page hides; a phone shows one section at a time (.worknext, 040-plan.css) */
const workNextUnder=secs=>(s=>s?`<div class="worknext">${s[4]||''}${workFold(s[0],s[1],s[2],s[3])}${s[5]||''}</div>`:'')(secs.find(x=>x[0]==='upnext'));
/* F686: Done shows the last DONE_LAST tasks that landed, and a link to all of them */
const DONE_LAST=3;
function workHTML(qs,pk,sh,shOb){
  histAsk();
  const use=S.snap.usage||[], ms=mergeRows(S.snap), ws=slots().filter(s=>s.state!=='merging'&&s.task), now=workNowIds();
  const up=workUpNext(qs,now), land=histLanded(S.snap), last=land.slice(0,DONE_LAST), badge=slotBadge(S.snap,ws.length);
  const nowRows=ws.map(slotRow).join('')+ms.map(mergeRow).join('');
  const meters=use.length?card(use.map(u=>meterHTML({name:u.name,pct:u.pct,said:u.pct+'%'})).join(''),'','data-k="usage"'):'';
  const parked=pk.length||sh.length||shOb?pk.map(q=>parkedCard(q)).join('')+shOb+sh.map(q=>shelvedCard(q)).join(''):'';
  const prs=S.snap.prs||[];  // BUG3: no Releases section: release cards stand in Up next, in queue order
  const all=[['now','Running',badge?badge+' slots':ws.length,(nowRows?card(nowRows,'','data-k="working"'):emptyCard('No agent is working.'))+(prs.length?card(prs.map(prRow).join(''),'','data-k="prs"'):'')],
    ['upnext','Up next',up.length,up.length?up.map(queueCard).join(''):emptyCard('Nothing queued.'),newReleaseCard(),obCards(x=>obActs(x,'queue')||(x.grip||x.waitset)&&x.state==='failed')],
    typeof goalRows==='function'&&(gs=>gs.length&&['goals','Goals',gs.length,card(gs.map(goalRow).join(''),'','data-k="goals"')])(goalRows()),  // F621
    typeof scheduledCard==='function'&&(S.snap.scheduled||[]).length&&(sr=>['scheduled','Scheduled',sr.length,scheduledCard(sr)||emptyCard('Nothing is scheduled.')])(scheduledRows()),  // F595
    ['parked','On hold',pk.length+sh.length,parked||emptyCard('Nothing is on hold.')],
    ['landed','Done',land.length,last.length?card(last.map(x=>histRow(x,'landed')).join(''),'','data-k="landed"')+(land.length>DONE_LAST?`<button class="chip" data-view="history">Show all done</button>`:''):emptyCard('Nothing has landed yet.')]].filter(Boolean), secs=all.filter(s=>!WORK_ELSEWHERE.includes(s[0]));
  const rail=WORK_RAIL.map(k=>all.find(s=>s[0]===k)).filter(Boolean).map(([k,name,n,h])=>k==='scheduled'?`<div class="sec" id="workside-scheduled">${esc(name)} · ${n}<span class="ln"></span></div>${h}`:workFold('side'+k,name,n,h)).join('');  // F691: Scheduled open, Done and On hold folded under it
  const cur=secs.some(x=>x[0]===S.workJump)?S.workJump:nowRows?'now':'upnext';  // not kept: with none picked it follows whether an agent works
  const jump=jumpBarHTML('work',secs.map(([k,name,n])=>[k,k==='now'&&badge?`${name} ${badge}`:name]),cur);  // the shown section's pill is marked (aria-current)
  const side=typeof workSideHTML==='function'?workSideHTML():'';  // F690: Goals, then Watchers: top right on wide screens, on top on a phone
  return `${ttydLine()}${controlsCard()}${meters}${workAddRow()}
    <div class="workmain">${side}<div class="worksecs">${jump}${secs.filter(x=>x[0]===cur).map(([k,name,n,h,before,after])=>`${before||''}${workFold(k,k==='now'?'Running now':name,n,h)}${after||''}`).join('')}${cur==='now'?workNextUnder(secs):''}</div>${rail?`<aside class="workrail" aria-label="Scheduled, done and on hold">${rail}</aside>`:''}</div>`;  // F691: the rail under Goals and Watchers on wide screens, under the sections on a phone
}
document.addEventListener('click',e=>{
  const x=e.target.closest('[data-workfold]');if(!x)return;
  const k=x.dataset.workfold;S.workOpen=S.workOpen||{};S.workOpen[k]=!workIsOpen(k);render(true);
});
/* F680: a jump bar is shared: Work's and Settings'. Each names its prefix on the bar (data-barfor, Work's by default):
   its marked key, how to open a section's fold, and its heads' ids (<prefix>-<key>) */
const JUMPS={work:{cur:()=>S.workJump||((document.querySelector('.workjump:not([data-barfor]) .chip.on')||{}).dataset||{}).workjump,mark:k=>{S.workJump=k},open:k=>{S.workOpen=S.workOpen||{};if(!workIsOpen(k))S.workOpen[k]=true}}};
const jumpFor=bar=>(bar&&bar.dataset.barfor)||'work';
/* the bar's HTML: secs are [key,name] */
const jumpBarHTML=(p,secs,cur)=>`<div class="workjump"${p==='work'?'':` data-barfor="${p}"`} role="navigation" aria-label="Sections">${secs.map(([k,name])=>`<button class="chip${cur===k?' on':''}" data-workjump="${esc(k)}"${cur===k?' aria-current="true"':''}>${esc(name)}</button>`).join('')}</div>`;
/* F487: a jump button opens its section and scrolls its head under the jump bar */
document.addEventListener('click',e=>{
  const x=e.target.closest('[data-workjump]');if(!x)return;
  const p=jumpFor(x.closest('.workjump')), J=JUMPS[p];if(!J)return;
  const k=x.dataset.workjump;J.mark(k);J.open(k);
  render(true);
  const el=document.getElementById(p+'-'+k), box=el&&el.closest('.body');if(!box)return;
  const bar=box.querySelector('.workjump');
  scrollGlide(box,b=>{const h=document.getElementById(p+'-'+k);return h?h.getBoundingClientRect().top-b.getBoundingClientRect().top+b.scrollTop-(bar?workBarBottom(b,bar):0)-8:b.scrollTop});  // BUG3: below the bar where it sticks, so the head is not under it
});
/* BUG3: the jump bar's own bottom, in the scroll box's frame: where its sticky top puts it, not a guess */
function workBarBottom(box,bar){
  const t=parseFloat(getComputedStyle(bar).top)||0;
  return t+bar.offsetHeight;
}
/* BUG3: the marked pill follows scroll: the last section whose head has reached the jump bar (a scroll listener, not an
   IntersectionObserver, as each render draws new heads); marked in place, no render */
function workSpy(box){
  const bar=box.querySelector('.workjump');if(!bar)return;
  const p=jumpFor(bar), J=JUMPS[p];if(!J)return;
  const top=box.getBoundingClientRect().top+workBarBottom(box,bar)+12, n=p.length+1;
  const heads=[...box.querySelectorAll(p==='work'?'.worksecs > .sec[id^="work-"]':`.${p}jumphead[id^="${p}-"]`)];if(!heads.length)return;
  let k=heads[0].id.slice(n);
  for(const h of heads)if(h.getBoundingClientRect().top<=top)k=h.id.slice(n);
  if(box.scrollTop+box.clientHeight>=box.scrollHeight-2)k=heads[heads.length-1].id.slice(n);  // at the end the last section is marked, even when its head cannot reach the bar
  if(J.cur()===k)return;
  J.mark(k);
  for(const c of bar.querySelectorAll('[data-workjump]')){const on=c.dataset.workjump===k;c.classList.toggle('on',on);if(on)c.setAttribute('aria-current','true');else c.removeAttribute('aria-current')}
}
document.addEventListener('scroll',e=>{
  const box=e.target&&e.target.closest?e.target.closest('.body'):null;
  if(box&&box.querySelector('.workjump'))workSpy(box);
},true);
/* B1006: a sideways swipe on the work list moves to the next chip (swipe left) or the previous one (swipe right), as a
   tap on that chip would; a drag mostly up or down stays a scroll, one that scrolled the list never steps (STYLE: a
   touch is one thing), and the chip bar, a row's grip, a lifted row and text boxes keep their own touches. The drawer's
   swipe leaves the work list to this one (186-swipe.js) */
let WSW=null;
document.addEventListener('touchstart',e=>{
  const t=e.touches[0], w=e.touches.length===1&&e.target.closest&&e.target.closest('.worksecs,.setsecs'), b=w&&w.closest('.body');
  WSW=w&&t.clientX>=WORK_EDGE&&!e.target.closest('.workjump,.grip,input,textarea,select')?{x:t.clientX,y:t.clientY,at:Date.now(),b,top:b?b.scrollTop:0}:null;
},{passive:true});
document.addEventListener('touchend',e=>{
  const s=WSW;WSW=null;const t=e.changedTouches&&e.changedTouches[0];if(!s||!t||S.drawer||(typeof DR!=='undefined'&&DR&&DR.on))return;
  const dx=t.clientX-s.x, dy=t.clientY-s.y;
  if(Math.abs(dx)<60||Math.abs(dx)<2*Math.abs(dy)||Date.now()-s.at>800||s.b&&Math.abs(s.b.scrollTop-s.top)>2)return;
  workSwipe(dx<0?1:-1,s.b);
},{passive:true});
document.addEventListener('touchcancel',()=>{WSW=null},{passive:true});
function workSwipe(step,box){
  const bar=(box||document).querySelector('.workjump'), J=JUMPS[jumpFor(bar)], cs=bar?[...bar.querySelectorAll('[data-workjump]')]:[];if(!cs.length||!J)return;
  const i=Math.max(0,cs.findIndex(c=>c.dataset.workjump===J.cur())), j=i+step;
  if(j<0||j>=cs.length)return;
  cs[j].click();
}
/* B1014: a swipe right on the work list still opens the sidebar when it starts at the left edge or when the first
   section is already shown (nothing to go back to); elsewhere it is the chips' (186-swipe.js asks this) */
const WORK_EDGE=40;
function workDrawerSwipe(el,x){
  const w=el.closest&&el.closest('.worksecs,.setsecs');if(!w)return true;
  if(x<WORK_EDGE)return true;
  const bar=(w.closest('.body')||document).querySelector('.workjump'), J=bar&&JUMPS[jumpFor(bar)], cs=bar?[...bar.querySelectorAll('[data-workjump]')]:[];
  return !cs.length||!J||Math.max(0,cs.findIndex(c=>c.dataset.workjump===J.cur()))===0;
}
