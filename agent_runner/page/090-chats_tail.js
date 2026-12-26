const greeting=()=>{const h=new Date().getHours();return h<12?'Good morning':h<18?'Good afternoon':'Good evening'};
/* F426a: Home is about the person: talk, answer, jump; the run and the plan are one line each, which opens its view */
function homeHTML(){
  const off=homeStart();  // F689: Home as before F669 (talk, what needs you at a glance, the run's line); Needs you has its own row (needsHTML)
  return `<div class="col">${off}<div class="greet">${LOGO()}${greeting()}</div><button class="btn${off?'':' acc'} talkbig" data-view="talk">${I.talk}Talk</button>${box('How can I help with the run?',keysLine(!!S.snap.chat_model))}${ttydLine()}
    ${homeChips()}${typeof goalFormHTML==='function'?goalFormHTML('home'):''}${needsSec(typeof needConcepts==='function'?needConcepts():'')}${typeof scheduledHTML==='function'?scheduledHTML():''}${homeSums()}${typeof goalHTML==='function'?goalHTML():''}</div>`;  // F595, F621
}
/* F669, F689: the Needs you view: what waits on you, then the concepts to pick; empty, it says so and shows what runs */
function needsHTML(){
  return `<div class="col">${homeStart()}${needsSec(typeof needConcepts==='function'?needConcepts():'')}${homeSums()}</div>`;
}
/* F689: Needs you's row icon, a bell */
I.needs=I.needs||ic('<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 20h4"/>');
/* F669: the concepts waiting for a pick that have no Needs you item of their own (one with an item is its card above) */
function needConcepts(){return(S.snap.concepts||[]).map((c,i)=>[c,i]).filter(([c])=>!c.history&&!c.building&&!(S.snap.needs||[]).some(n=>n.id===c.id)).map(([c,i])=>typeof conceptCard==='function'?conceptCard(c,i):'').join('')}
/* the chat that last had something said in it, pinned or not, and the one run control that fits now */
function homeChips(){
  const last=chatSort(chats(),[]).find(s=>s.at>0), c=controlOf(cardControls(S.snap).find(k=>k==='pause'||k==='go_on'));
  return `<div class="chips homechips">${last?`<button class="chip" data-thread="${esc(last.name)}" title="${esc(chatTitle(last))}">${I.back}Last chat</button>`:''}<button class="chip" data-about="new">${I.plus}Add a task</button><button class="chip" data-goal="open">${I.plus}Goal</button>${c?`<button class="chip${ctlBusy(c.key)?' busy':''}" data-ctl="${esc(c.key)}">${I[CTL_ICON[c.key]]}${esc(c.label)}</button>`:''}<button class="chip" data-quick="since">${I.clock}What changed</button><button class="chip" data-about="audit">Audit</button><button class="chip" data-quick="newproject" title="Plan a brand new project in a chat; it offers names at the end">${I.plus}New project</button></div>${obCards(x=>/^(pause|go_on):/.test(x.ctl||''))}`;
}
const homeSums=()=>card([['status','Running now',homeStatus(S.snap,working_())],['plan','Up next',homePlan(S.snap)]].map(([v,l,w])=>`<button class="fold sumrow" data-view="${v}" data-k="sum:${v}" data-v="${esc(w)}"><span class="grow ell">${esc(w)}</span><span class="small">${l}</span><span class="chev">${I.chev}</span></button>`).join(''),'sums','data-k="sums"');
function homeStatus(snap,ws){
  if(snap.up===false)return 'No run is up';
  const m=mergeRows(snap).length, n=ws.filter(s=>s.state!=='merging').length, st=runPill(snap).text;
  return(st&&st!=='Running'?st+' · ':'')+([n?`${n} working`:'',m?`${m} finishing up`:''].filter(Boolean).join(', ')||'No agent is working');
}
function homePlan(snap){
  const n=planQueue(snap).length, q=releasesOn(snap)&&planReleases(snap).find(x=>!x.placeholder), r=q&&q.release;
  const w=r&&({releasing:'releasing now',blocked:'next release blocked',next:'release next',waits:`next release waits for ${(r.waits||[]).length}`})[r.state];
  return(n?`${n} left`:'The queue is empty')+(w?', '+w:'');
}
/* B120: without ttyd, one line says a chat needs it to show its session, with this machine's install command */
const ttydLine=()=>S.snap.terminal_mode==='install'?`<div class="small ttyd" data-ttyd>A chat shows the real session with ttyd, which this machine lacks: ${S.snap.ttyd_install?`install it with <code>${esc(S.snap.ttyd_install)}</code>`:'install your platform\'s ttyd package'}.</div>`:'';
const needsSec=(more='')=>{const cs=chatNeedsShown();  // B832: a chat's question first; F669: more, concept cards after the items
  const total=S.snap.needs.length+cs.length+(typeof reviewCount==='function'&&reviewCount()?1:0);  // B1049: the count of the items listed here; F733d: the review line is one
  return `<div class="sec"><span>Needs you</span>${total?` · <span data-k="n:needs" data-v="${total}">${total}</span>`:''}<span class="ln"></span></div>${typeof digestCard==='function'?digestCard():''}${typeof reviewLine==='function'?reviewLine():''}${obCards(x=>x.need)}${cs.map(chatNeedCard).join('')}${S.snap.needs.length?S.snap.needs.map(needCard).join(''):cs.length||more||(typeof reviewCount==='function'&&reviewCount())?'':emptyCard('Nothing needs you.')}${more}${typeof needFilteredFold==='function'?needFilteredFold():''}`};
/* F193: with releases off, only a New release sent before that, until it is settled */
/* F186: New release: says which release is open already, and then asks before it queues another */
function newReleaseCard(){
  if(!releasesOn(S.snap))return obCards(x=>obActs(x,'release'));
  const ws=working_(), said=S.snap.release_said||'';
  const acts=(S.snap.release_acts||[]).filter(k=>ws.length||k!=='release_wait').map(controlOf).filter(Boolean);
  const sure=acts.filter(c=>c.confirm&&S.sure===c.key).map(c=>ctlSure(c)).join('');
  return obCards(x=>obActs(x,'release'))+card(`<div class="srow"><div class="row"><div class="grow"><b>New release</b>${sure?'':`<div class="small" data-k="relsaid" data-v="${esc(said)}">${esc(said?said+'.':ws.length?`Waits for the ${ws.length} task${ws.length>1?'s':''} still working.`:'Releases what has landed.')}</div>`}</div></div>${sure||`<div class="btns">${acts.map((c,i)=>`<button class="btn ${i===0?'acc':''}${ctlBusy(c.key)?' busy':''}" data-ctl="${esc(c.key)}">${esc(c.label)}</button>`).join('')}</div>`}</div>`,'','data-k="release"')}
/* F426f: the page's one age helper; `tail` (' ago', in a sentence) follows every age but now */
const agoWords=(at,tail='')=>{const m=Math.max(0,Math.round((Date.now()-new Date(at).getTime())/60000));return isNaN(m)?'':m<1?'now':(m<60?`${m} min`:m<48*60?`${Math.floor(m/60)} h`:`${Math.floor(m/1440)} d`)+tail};

/* F206: the title's switcher: the chats in the sidebar's order, each with its last line */
function chatsSheet(){
  const g=shownChats(), row=s=>{
    if(s.response)return `<button class="it swc response" data-thread="${esc(s.name)}" data-k="swc:${esc(s.name)}"><span class="grow"><span class="ell">${esc(s.label)}</span><span class="small ell">${esc('You: '+plain(s.answer))}</span></span>${responseNew(s)}</button>`;  // F425b
    const n=s.name, f=S.feeds[n], said=plain(chatLast(feedOf(n),busy(n))), on=S.thread===n;
    return `<button class="it swc" data-thread="${esc(n)}" data-k="swc:${esc(n)}"${on?' aria-current="true"':''}><span class="grow"><span class="ell">${esc(chatTitle(s))}</span><span class="small ell">${esc(said||(f?' ':'Loading…'))}</span></span>${replyDue(s)?'<span class="bdot" role="img" aria-label="needs your reply"></span>':on?I.check:''}</button>`};
  const n=S.thread, own=n&&sessionOf(n)&&!isAgent(n);
  return `<h2>Chats</h2>${g.top.map(row).join('')}${quietHTML(g.quiet,row,'sec')}${own?`<div class="btns"><button class="btn" data-ren="${esc(n)}">Rename this chat</button></div>`:''}`;
}
function chatsLoad(){for(const s of chats().slice(0,40))if(!S.feeds[s.name]||Date.now()-(S.feeds[s.name].at||0)>4000)loadFeed(s.name)}
setInterval(()=>{if(S.sheet==='chats'&&!document.hidden)chatsLoad()},5000);
/* F650: a DECIDE question or answer whose words are wider than their box scroll sideways on their own (.marq: pause,
   slide to the end, pause, back), so the whole text can be read. Only when they overflow; a tap stops it and lets the
   words wrap (.marqstop), hover pauses it, and under reduced motion they wrap at once. Marked after each change of the
   page by marqSweep(), measured with the class off; the slide is the box's own scroll place (marqStep), not a style */
const MARQ_SEL='.qcard .q,.qcard .ell,.qcard .btn,.card.need .q,.card.need .btns .btn';
const MARQ_PAUSE=.2, MARQ_PX_S=30;  // a share of the loop at each end; the slide's speed in px a second
function marqSweep(root){
  const still=matchMedia('(prefers-reduced-motion:reduce)').matches;
  for(const el of (root||document).querySelectorAll(MARQ_SEL)){
    const t=el.textContent;
    if(el._marqT!==t){el._marqT=t;el.classList.remove('marqstop')}
    if(el.classList.contains('marqstop'))continue;
    const had=el.classList.contains('marq');if(had)el.classList.remove('marq');
    const d=el.scrollWidth-el.clientWidth;
    if(d>1&&el.clientWidth>0){
      if(still){el.classList.add('marqstop');continue}
      el.classList.add('marq');if(!had)el._marq0=performance.now();
      el._marqMs=(2*d/MARQ_PX_S)/(1-2*MARQ_PAUSE)*1000;
    }else if(had)el.scrollLeft=0;
  }
  if(document.querySelector('.marq'))marqRun();
}
/* where a slide stands at time `now`: 0 at rest, to the end and back, eased */
function marqAt(el,now){
  const d=el.scrollWidth-el.clientWidth, p=((now-el._marq0)%el._marqMs)/el._marqMs, h=MARQ_PAUSE, run=.5-h;
  const ease=x=>x<.5?2*x*x:1-2*(1-x)*(1-x);
  return p<h?0:p<.5?ease((p-h)/run)*d:p<1-h?d:(1-ease((p-1+h)/run))*d;
}
let MARQ_LAST=0;
function marqStep(now){
  const dt=MARQ_LAST?now-MARQ_LAST:0;MARQ_LAST=now;
  for(const el of document.querySelectorAll('.marq')){if(el.matches(':hover,:focus-visible')){el._marq0+=dt;continue}el.scrollLeft=marqAt(el,now)}
}
let MARQ_RUN=0;
function marqRun(){if(MARQ_RUN)return;MARQ_LAST=0;const go=now=>{if(!document.querySelector('.marq')){MARQ_RUN=0;return}marqStep(now);MARQ_RUN=requestAnimationFrame(go)};MARQ_RUN=requestAnimationFrame(go)}
let MARQ_SOON=0;  // a timer, not a frame: a hidden page draws no frames, and its words are measured all the same
const marqSoon=()=>{if(!MARQ_SOON)MARQ_SOON=setTimeout(()=>{MARQ_SOON=0;marqSweep()},50)};
new MutationObserver(marqSoon).observe(document.documentElement,{childList:true,subtree:true,characterData:true});
addEventListener('resize',marqSoon);
document.addEventListener('pointerdown',e=>{const m=e.target.closest&&e.target.closest('.marq');if(m){m.classList.remove('marq');m.scrollLeft=0;m.classList.add('marqstop')}},true);
/* B1045: the run is told which chat this page shows, and whether it is in front, every FOCUS_PING_MS: an idle close keeps it */
function chatViewer(){try{return sessionStorage.arViewer||(sessionStorage.arViewer=Math.random().toString(36).slice(2,12))}catch(e){return chatViewer.v||(chatViewer.v=Math.random().toString(36).slice(2,12))}}
function chatFocusPing(){if(typeof tq!=='function')return;
  fetch(tq('act'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'chat_focus',args:{viewer:chatViewer(),chat:chatFocusOf(FD.n),visible:!document.hidden}})}).catch(()=>{})}
setInterval(chatFocusPing,30000);  // control_focus.FOCUS_PING
document.addEventListener('visibilitychange',chatFocusPing);
/* F758 (concept K53, option A): a DECIDE answered elsewhere (Needs you, a plan command, a concept approved) closes in
   the chat: the card stays, its pick ticked, when it was answered, no buttons; nothing is sent to the chat. Its ✕ puts it away */
/* B1242: like the task card (F584a, F685), it shows open, then QSHUT_AUTO ms later minimizes to a chip on the session's chip
   row: the question, shortened, and the pick; the chip's tap opens it again (data-qsopen), its head's tap minimizes it (data-qsmin) */
const QSHUT_AUTO=4000, QSHUT={seen:new Map(),open:new Set(),min:new Set()};
const qshutShort=(s,max=40)=>{s=String(s||'').replace(/\s+/g,' ').trim();return s.length>max?s.slice(0,max-1).trimEnd()+'…':s};
function closedCard(n){
  const l=(FD.n===n&&FD.live&&FD.live.closed)||[], k=l.filter(c=>!QN.gone.has(questionKey(n,c.id))).slice(-1)[0];
  if(!k)return '';
  const key=questionKey(n,k.id);
  if(!QSHUT.seen.has(key)){QSHUT.seen.set(key,Date.now());setTimeout(()=>render(true),QSHUT_AUTO+50)}
  const min=QSHUT.min.has(key)||!QSHUT.open.has(key)&&Date.now()-QSHUT.seen.get(key)>=QSHUT_AUTO;
  const pick=k.pick||'answered elsewhere';
  if(min)return `<button type="button" class="chip qschip" data-qsopen="${esc(k.id)}" aria-expanded="false" aria-label="Show question, answered: ${esc(pick)}" data-k="qshut:${esc(n)}" data-v="min"><span class="ell">${esc(qshutShort(k.question))}</span> · <b>${esc(pick)}</b></button>`;
  const ago=k.at?agoWords(k.at*1000,' ago'):'', opts=(k.options||[]).map(o=>typeof o==='string'?o:o.name||'');
  const row=o=>{const on=!!k.pick&&o===k.pick;return `<div class="qshutopt${on?' on':''}">${on?`<span class="qshuttick" aria-label="picked">${I.check}</span>`:'<span class="qshuttick" aria-hidden="true"></span>'}<span class="grow">${esc(o)}</span></div>`};
  return `<div class="card qcard qshut" role="group" aria-label="Question, answered" data-k="qshut:${esc(n)}" data-v="${esc(k.id)}"><div class="row"><button type="button" class="grow small qshuthead" data-qsmin="${esc(k.id)}" aria-expanded="true" aria-label="Minimize question">${esc(k.pick?'Answered':'Answered elsewhere')}${ago?` · ${esc(ago)}`:''}</button><button type="button" class="btn" data-qshut="${esc(k.id)}" aria-label="Put away">✕</button></div><div class="q said">${esc(k.question)}</div>${opts.map(row).join('')}</div>`;
}
document.addEventListener('click',e=>{
  const o=e.target.closest('[data-qsopen]'), m=o?null:e.target.closest('[data-qsmin]');if(!o&&!m)return;
  const key=questionKey(S.thread,o?o.dataset.qsopen:m.dataset.qsmin);
  if(o){QSHUT.open.add(key);QSHUT.min.delete(key)}else{QSHUT.min.add(key);QSHUT.open.delete(key)}
  render(true);
});
document.addEventListener('click',e=>{
  const el=e.target.closest('[data-qshut]');if(!el)return;
  QN.gone.add(questionKey(S.thread,el.dataset.qshut));
  try{store.set(QGONE_KEY,JSON.stringify([...QN.gone].slice(-100)))}catch(e){}
  render(true);
});
