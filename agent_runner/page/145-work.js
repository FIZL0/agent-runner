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
const WORK_OPEN={now:1,prs:1,upnext:1,goals:1,scheduled:1,landed:1,parked:1,sidelanded:1,sidegoals:1,sidewatchers:1};
const workIsOpen=k=>{const o=(S.workOpen||{})[k];return o===undefined?!!WORK_OPEN[k]:!!o};
/* F696 (concept K47, option A): the folds a person set are remembered over a reload (only theirs: Needs you never folds by itself) */
if(typeof store!=='undefined'&&!S.workOpen)try{S.workOpen=JSON.parse(store.get('workOpen')||'{}')}catch(e){S.workOpen={}}
/* F696: a list shows WORK_FEW rows, then Show all: in place up to WORK_MORE, past that the full list with a search
   (S.workMore[k]: 0, 1 or 2; S.workFind[k]: the search's words) */
const WORK_FEW=5, WORK_MORE=15;
const workText=h=>h.replace(/<[^>]*>/g,' ').toLowerCase();
function workList(k,rows,wrap,every){  // F887: every: all rows at once, no Show all; a search past WORK_MORE
  const m=every?(rows.length>WORK_MORE?2:1):(S.workMore||{})[k]||0, find=((S.workFind||{})[k]||'').trim().toLowerCase();
  const shown=m>=2?rows.filter(r=>!find||workText(r).includes(find)):rows.slice(0,m?WORK_MORE:WORK_FEW);
  const body=shown.map(r=>`<div class="workrow">${r}</div>`).join('');
  const more=!every&&m<2&&rows.length>(m?WORK_MORE:WORK_FEW)?`<button class="chip" data-workmore="${esc(k)}">${m?'Open the full list':'Show all'} · ${rows.length}</button>`:'';
  const search=m>=2?`<input class="fld worksearch" type="search" placeholder="Search" aria-label="Search" data-f="worksearch-${esc(k)}" data-worksearch="${esc(k)}">`:'';
  return `${search}<div data-worklist="${esc(k)}">${wrap?wrap(body):body}</div>${more}`;
}
window.addEventListener('click',e=>{  // on window: tests slice the page's first document listeners
  const x=e.target.closest('[data-workmore]');if(!x)return;
  const k=x.dataset.workmore;S.workMore=S.workMore||{};S.workMore[k]=((S.workMore[k]||0)+1);render(true);
});
window.addEventListener('input',e=>{
  const x=e.target.closest&&e.target.closest('[data-worksearch]');if(!x)return;
  const k=x.dataset.worksearch, f=x.value.trim().toLowerCase();S.workFind=S.workFind||{};S.workFind[k]=x.value;
  const l=document.querySelector(`[data-worklist="${k}"]`);if(!l)return;
  for(const r of l.querySelectorAll('.workrow'))r.hidden=!!f&&!r.textContent.toLowerCase().includes(f);  // in place: no redraw under the typing
});
/* a folded section: its head is a fold, as a row's (S.workOpen[k]) */
function workFold(k,name,n,h){
  const open=workIsOpen(k);
  return `<div class="sec" id="work-${esc(k)}"><button class="fold secfold" data-workfold="${esc(k)}" aria-expanded="${open}">${esc(name)}${n?` · ${n}`:''}<span class="chev">${I.chev}</span></button><span class="ln"></span></div>${!open?'':WORK_OPEN[k]?h:foldIn('work:'+k,h)}`;  // the sections open by default draw their rows in place, not in a fold's box: going to the pick mode, a box would leave as a picture over it
}
/* F686 (concept K44, option B): Work stands for Running now, Up next and Done: one section shows at a time, picked
   with its pill; Goals has its own row. The run's bar stays on top, so Lazyrunner's run keys keep working */
const WORK_ELSEWHERE=['goals','scheduled','followups','parked','landed'];
/* F691 (concept K46, option C): the right-hand column holds, under Goals and Watchers (workside), these sections
   (workrail): on a phone they stand under the shown section, in the one column */
const WORK_RAIL=['landed','parked','scheduled','followups'];  // F875: Follow-ups folded by default  // F696: Done, On hold, then the other lists (F714: Needs you has its own menu)
/* F691: Work's row of add buttons, under the run bar; the goal and watcher text boxes open under it */
const workAddRow=()=>`<div class="chips workadds" role="group" aria-label="Add"><button class="chip" data-about="new">${I.plus}Task</button><button class="chip" data-about="newconcept">${I.plus}Concept</button><button class="chip" data-watch="open">${I.plus}Watcher</button><button class="chip" data-goal="open">${I.plus}Goal</button></div>${typeof goalFormHTML==='function'?goalFormHTML('work'):''}${typeof watcherFormHTML==='function'?watcherFormHTML():''}`;
/* F696: a goal's progress: how many of its tasks have landed */
function workGoalDone(g,land){
  const ts=g.tasks||[], ids=new Set(land.map(x=>x.id)), d=ts.filter(t=>ids.has(t.id)).length;
  return ts.length?`<div class="meter workprog"><span>Done</span><div class="bar"><i style="width:${Math.round(100*d/ts.length)}%"></i></div><span class="r">${d} of ${ts.length}</span></div>`:'';
}
/* F696: Work's Goals (each with its progress) and Watchers, each a column of its own on a wide screen; folded as the rest */
function workSide(land){
  const gs=typeof goalRows==='function'?goalRows():[], ws=typeof watcherRows==='function'?watcherRows():[];
  const g=gs.length?`<div class="workpart" data-part="goals">${workFold('sidegoals','Goals',gs.length,card(gs.map(x=>workGoalDone(x,land)+goalRow(x)).join(''),'','data-k="goals"'))}</div>`:'';
  const w=ws.length?`<div class="workpart" data-part="watchers">${workFold('sidewatchers','Watchers',ws.length,card(ws.map(watcherRow).join(''),'','data-k="watchers"'))}</div>`:'';
  return g||w?`<aside class="workside" aria-label="Goals and watchers">${g}${w}</aside>`:'';
}
function workHTML(qs,pk,sh,shOb){
  histAsk();
  const use=S.snap.usage||[], ms=mergeRows(S.snap), ws=slots().filter(s=>s.state!=='merging'&&s.task), now=workNowIds();
  const up=workUpNext(qs,now), land=histDone(S.snap), badge=slotBadge(S.snap,ws.length);
  const nowRows=ws.map(slotRow).join('')+(ms.length?`<div class="mghead small" data-k="mq:now">Merge queue</div>`+mergeGroups(ms).map(mergeGroupHTML).join(''):'');  // B1156; T143: not map's index as the word
  const meters=use.length?card(use.map(u=>meterHTML({name:u.name,pct:u.pct,said:u.pct+'%'})).join(''),'','data-k="usage"'):'';
  const parked=pk.length||sh.length||shOb?shOb+workList('parked',[...pk.map(q=>parkedCard(q)),...sh.map(q=>shelvedCard(q))].reverse(),null,true):'';  // F887: every row, the last parked on top
  const prs=S.snap.prs||[];  // BUG3: no Releases section: release cards stand in Up next, in queue order
  const mq=S.snap.merge_queue||{rows:[]};  // F927: the merge queue in order (it was on the old Running now page)
  const all=[['now','Running',badge?badge+' slots':ws.length,(nowRows?card(nowRows,'','data-k="working"'):emptyCard('No agent is working.'))+((mq.rows||[]).length?queueHTML(mq):'')+(prs.length?card(prs.map(prRow).join(''),'','data-k="prs"'):'')],
    ['upnext','Up next',up.length,up.length?up.map(queueCard).join(''):emptyCard('Nothing queued.'),newReleaseCard(),obCards(x=>obActs(x,'queue')||(x.grip||x.waitset)&&x.state==='failed')],
    typeof goalRows==='function'&&(gs=>gs.length&&['goals','Goals',gs.length,card(gs.map(goalRow).join(''),'','data-k="goals"')])(goalRows()),  // F621
    typeof scheduledCard==='function'&&(S.snap.scheduled||[]).length&&(sr=>['scheduled','Scheduled',sr.length,scheduledCard(sr)||emptyCard('Nothing is scheduled.')])(scheduledRows()),  // F595
    typeof followupsCard==='function'&&(fr=>fr.length&&['followups','Follow-ups',fr.length,followupsCard(fr)])(followupRows()),  // F875
    ...(typeof laneSection==='function'?laneRows().map(laneSection):[]),  // F773: a branch main has moved past
    ['parked','On hold',pk.length+sh.length,parked||emptyCard('Nothing is on hold.')],
    ['landed','Done',land.length,land.length?workList('landed',land.map(x=>histRow(x,'landed')),b=>card(b,'','data-k="landed"')):emptyCard('Nothing has landed yet.')]].filter(Boolean), secs=all.filter(s=>!WORK_ELSEWHERE.includes(s[0]));
  const rail=WORK_RAIL.map(k=>all.find(s=>s[0]===k)).filter(Boolean).map(([k,name,n,h])=>`<div class="workpart" data-part="${esc(k)}">${k==='scheduled'?`<div class="sec" id="workside-scheduled">${esc(name)} · ${n}<span class="ln"></span></div>${h}`:workFold('side'+k,name,n,h)}</div>`).join('');  // F696: Done, Needs you, On hold, Scheduled: each its own box, a row of them on a wide screen
  const pick=WORK_RAIL_JUMP.includes(S.workJump)?S.workPage:S.workJump;  // B1058: a Done or On hold chip scrolls, it keeps the shown section
  const cur=secs.some(x=>x[0]===pick)?pick:nowRows?'now':'upnext';  // not kept: with none picked it follows whether an agent works
  const railJ=WORK_RAIL_JUMP.filter(k=>all.some(s=>s[0]===k)).map(k=>[k,all.find(s=>s[0]===k)[1]]);  // B1058: Done and On hold chips scroll to the rail's boxes
  const jump=jumpBarHTML('work',[...secs.map(([k,name,n])=>[k,k==='now'&&badge?`${name} ${badge}`:name]),...railJ],WORK_RAIL_JUMP.includes(S.workJump)?S.workJump:cur);  // the shown section's pill is marked (aria-current)
  const side=workSide(land);  // F690: Goals, then Watchers: on top on a phone; F696: two columns beside Running on a wide screen
  return `${ttydLine()}${stalledHTML()}<div class="workbar">${controlsCard()}${meters}</div>${workAddRow()}
    <div class="workmain">${side}<div class="worksecs">${jump}${secs.map(([k,name,n,h,before,after])=>`<div class="workpart" data-part="${esc(k)}">${before||''}${workFold(k,k==='now'?'Running now':name,n,h)}${after||''}</div>`).join('')}</div>${rail?`<aside class="workrail" aria-label="Done, on hold and scheduled">${rail}</aside>`:''}</div>`;  // F696: every section drawn; B1091: a phone too lists them all (no .workoff), so each chip has a head to scroll to  // F691: the rail under Goals and Watchers on wide screens, under the sections on a phone
}
document.addEventListener('click',e=>{
  const x=e.target.closest('[data-workfold]');if(!x)return;
  const k=x.dataset.workfold;S.workOpen=S.workOpen||{};S.workOpen[k]=!workIsOpen(k);
  if(typeof store!=='undefined')store.set('workOpen',JSON.stringify(S.workOpen));  // F696: remembered
  render(true);
});
/* F680: a jump bar is shared: Work's and Settings'. Each names its prefix on the bar (data-barfor, Work's by default):
   its marked key, how to open a section's fold, and its heads' ids (<prefix>-<key>) */
/* B1058: the rail's sections that get a chip (Done, On hold): their heads are work-side<key>, their folds side<key> */
const WORK_RAIL_JUMP=['landed','parked'];
const workJumpId=k=>WORK_RAIL_JUMP.includes(k)?'side'+k:k;
const JUMPS={work:{cur:()=>S.workJump||((document.querySelector('.workjump:not([data-barfor]) .chip.on')||{}).dataset||{}).workjump,mark:k=>{S.workJump=k;if(!WORK_RAIL_JUMP.includes(k))S.workPage=k},open:k=>{const f=workJumpId(k);S.workOpen=S.workOpen||{};if(!workIsOpen(f))S.workOpen[f]=true},id:workJumpId,key:i=>WORK_RAIL_JUMP.includes(i.replace(/^side/,''))?i.replace(/^side/,''):i}};
const jumpFor=bar=>(bar&&bar.dataset.barfor)||'work';
/* the bar's HTML: secs are [key,name] */
const jumpBarHTML=(p,secs,cur)=>`<div class="workjump"${p==='work'?'':` data-barfor="${p}"`} role="navigation" aria-label="Sections">${secs.map(([k,name])=>`<button class="chip${cur===k?' on':''}" data-workjump="${esc(k)}"${cur===k?' aria-current="true"':''}>${esc(name)}</button>`).join('')}</div>`;
/* F487: a jump button opens its section and scrolls its head under the jump bar */
document.addEventListener('click',e=>{
  const x=e.target.closest('[data-workjump]');if(!x)return;
  const p=jumpFor(x.closest('.workjump')), J=JUMPS[p];if(!J)return;
  const k=x.dataset.workjump;J.mark(k);J.open(k);
  render(true);
  const id=p+'-'+(J.id?J.id(k):k), el=document.getElementById(id), box=el&&el.closest('.body');if(!box)return;
  const bar=box.querySelector('.workjump');
  scrollGlide(box,b=>{const h=document.getElementById(id);return h?h.getBoundingClientRect().top-b.getBoundingClientRect().top+b.scrollTop-(bar?workBarBottom(b,bar):0)-8:b.scrollTop});  // BUG3: below the bar where it sticks, so the head is not under it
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
  const heads=[...box.querySelectorAll(p==='work'?'.worksecs .sec[id^="work-"],'+WORK_RAIL_JUMP.map(r=>`#work-side${r}`).join(','):`.${p}jumphead[id^="${p}-"]`)].filter(h=>h.getClientRects().length);if(!heads.length)return;  // F696: the shown sections only; B1058: and Done, On hold
  const kOf=h=>J.key?J.key(h.id.slice(n)):h.id.slice(n);
  let k=kOf(heads[0]);
  for(const h of heads)if(h.getBoundingClientRect().top<=top)k=kOf(h);
  if(box.scrollTop+box.clientHeight>=box.scrollHeight-2)k=kOf(heads[heads.length-1]);  // at the end the last section is marked, even when its head cannot reach the bar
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
