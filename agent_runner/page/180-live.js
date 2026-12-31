/* --- live data --------------------------------------------------------------------------------------------- */
let RUN_VERSION='';  // F90
/* F149: the popup over the view when the run serves another page than this one, or needs a restart (pageNews). Refresh
   keeps what is written: boxes and the outbox are kept as they are typed, the rest by keepTyped(). */
const LATER_KEY='ar-later', TYPED_KEY='ar-typed:'+(HOME_PAGE?'home:':'')+(HKEY||document.title);  // F432: the off page leaves the run page's words alone
S.later=tabStore.get(LATER_KEY).split(' ').filter(Boolean);
const newsNow=()=>pageNews(S.snap,PAGE_PRINT.startsWith('/*')?'':PAGE_PRINT,S.later);
function newsHTML(x){
  const later=`<button class="btn" data-newslater="${esc(x.key)}">Later</button>`;
  if(x.kind==='refresh')return `<div>A new version of this page is ready</div><div class="btns"><button class="btn acc" data-newsrefresh>Refresh</button>${later}</div>`;
  if(HOME_PAGE)return `<div>A new version is ready. Restart Runner Home to use it.</div><div class="btns">${later}</div>`;
  const rc=controlOf('restart');
  return `<div>A new version is ready. ${rc?'Restart the run to use it.':'Stop the run and start it again to use it.'}</div>${rc&&S.sure==='restart'?ctlSure(rc):`<div class="btns">${rc?`<button class="btn acc${ctlBusy('restart')?' busy':''}" data-ctl="restart">Restart the run</button>`:''}${later}</div>`}`;
}
function newsDraw(){const x=newsNow(), el=$('news');el.hidden=!x;setHTML(el,x?newsHTML(x):'');if(typeof SELF!=='undefined'&&SELF.back)requestAnimationFrame(selfBack)}
/* F126a: the run's own words on its pages, Home's on Home and All projects */
function loginDraw(){const t=HOME_PAGE||atAll()?H.login:S.snap.claude_login, el=$('login'), was=!el.hidden;el.hidden=!t;setHTML(el,t?`${I.alert}<span>${esc(t)}</span><button class="btn" data-login>Log in again</button>`:'');if(!t&&was&&S.sheet==='login'){closeSheet();toast('The login is renewed')}}
/* F402b3b: no run is up and the page-only process serves this page: said on every view, with Start */
function offDraw(){
  const el=$('runoff'), on=runOff(S.snap,{home:HOME_PAGE||atAll(),view:S.view,thread:S.thread}), c=on&&controlOf('start'), busy=c&&ctlBusy('start');
  el.hidden=!c;setHTML(el,c?`<span>${busy?'Starting the run…':'The run is not running'}</span><button class="btn acc${busy?' busy':''}" data-ctl="start">${esc(c.label)}</button>`:'');
}
function newsLater(key){S.later=[...S.later.filter(k=>k!==key),key].slice(-20);tabStore.set(LATER_KEY,S.later.join(' '));S.sure=null;render(true)}
const devTyped=()=>Object.keys(S.f).some(k=>k.startsWith('dev:'));
/* the words no store has yet, for the page that comes next; false when this browser keeps nothing */
function keepTyped(){
  const f=Object.fromEntries(Object.entries(S.f).filter(([k])=>!k.startsWith('dev:')&&!k.startsWith('givesec:')));
  const atts=Object.fromEntries(Object.entries(S.atts).map(([k,l])=>[k,l.filter(a=>a.path).map(a=>({name:a.name,path:a.path,...(a.ref?{ref:true}:{})}))]).filter(([,l])=>l.length));
  const some=Object.keys(f).length||Object.keys(atts).length||S.ren, text=some?JSON.stringify({f,atts,ren:S.ren,setOpen:S.setOpen,setAway:S.setAway||Date.now()}):'';
  tabStore.set(TYPED_KEY,text);
  const ta=document.querySelector('[data-in]');
  return tabStore.get(TYPED_KEY)===text&&(!ta||!ta.value||HI.i!==null||store.get(DRAFT_KEY(boxKey()))===ta.value)
    &&!S.draftLost&&(!S.ob.length||store.get(OB_KEY)===JSON.stringify(S.ob));
}
function takeTyped(){
  let k=null;try{k=JSON.parse(tabStore.get(TYPED_KEY)||'null')}catch(e){}
  tabStore.set(TYPED_KEY,'');
  if(!k||typeof k!=='object')return;
  S.f={...S.f,...k.f};S.atts=Array.isArray(k.atts)?{[boxKey()]:k.atts}:k.atts||{};S.ren=k.ren||null;S.setOpen={...S.setOpen,...k.setOpen};S.setAway=Number(k.setAway)||0;
}
function newsRefresh(){
  const said=refreshHold({mic:!!(TK.rec||TK.ear||DK.rec),uploading:Object.values(S.atts).flat().some(a=>!a.path&&!a.err),form:devTyped(),secret:Object.keys(S.f).some(k=>k.startsWith('givesec:')&&S.f[k]),unkept:!keepTyped()});
  if(said){toast(said,true);return false}  // F401: what asked is told that it is held
  if(typeof selfKeep==='function')selfKeep();  // F207: back to the same place
  location.reload();return true;
}
function takeSnap(s){
  if(!s||s.error){if(s&&s.error)toast(s.error,true);return}
  if(s.version)RUN_VERSION=s.version;
  if(snapStale(S.snapLast,s))return;  // B1299b: built before one already shown, or before a run control's answer
  S.snapLast=snapMark(S.snapLast,s);
  if(typeof labShown==='function'&&typeof labKept==='function')s=labShown(s,labKept());  // the lab's own settings
  if(typeof labReviewShown==='function'&&typeof labReviewKept==='function')s=labReviewShown(s,labReviewKept());  // and its changes to review
  const booted=!!s.boot&&s.boot!==S.snap.boot;
  if(s.queue){const said=addedWaits(S.queued,s);S.queued=[...new Set([...(S.queued||[]),...s.queue.map(q=>q.id)])];if(said)toast(said)}  // F402c1
  S.snap={...S.snap,...s};S.snapRaw={...S.snap};S.snapAt=Date.now();  // F508: as the run sent it, for a refused act's change to go back
  if(S.delGone&&S.delGone.length&&Array.isArray(S.snap.sessions))S.snap.sessions=S.snap.sessions.filter(x=>!S.delGone.includes(x.name));  // B876: chats deleted here stay off
  if(!HOME_PAGE)document.title=pageTitle(S.snap.project);  // B153
  if(OB.offline)drain();  // F137: the run answers again: the outbox goes on at once
  S.snap.needs=needsShown(S.snap.needs,S.gone,Date.now());  // B138: a snapshot taken before an answer keeps it off
  if(booted){S.oldRun=false;obBoot(s.boot);if(S.view==='settings'&&(S.setErr||S.set))loadSettings()}  // B164
  // F137: a chat the outbox still starts is named by new_control's answer (obSettle), not by this guess
  if(S.waitNew&&S.waitNew.ph&&S.ob.some(y=>'@'+y.cid===S.waitNew.ph)){for(const nm of chats().map(c=>c.name).filter(x=>!S.waitNew.known.includes(x)&&Date.now()-((S.feeds[x]||{}).at||0)>4000))loadFeed(nm)}  // B898: its answer may be lost: the fresh chat's transcript tells (obSeen)
  else if(S.waitNew){const fresh=chats().map(c=>c.name).filter(x=>!S.waitNew.known.includes(x));
    if(fresh.length){const nm=fresh.sort((a,b)=>b.slice(1)-a.slice(1))[0], ph=S.waitNew.ph, ws=S.waitNew.sent;S.waitNew=null;if(ws)carrySent(nm,ws.j,ws.ask);  // F137: its waiting messages go there
      if(ph){obChange(b=>obName(b,ph,nm));boxMove(ph,nm);drain()}if(!ph||S.thread===ph)open(nm,!!ph);else render();return}
    if(Date.now()-S.waitNew.at>60000)S.waitNew=null}
  for(const w of working_())if(!S.feeds[w.name]||Date.now()-(S.feeds[w.name].at||0)>15000)loadFeed(w.name);
  if(S.kept)keptCheck();  // B177
  for(const x of S.snap.sessions||[])if(x.task||x.link)S.last[x.name]={task:x.task,title:x.title,link:x.link};  // F114: what it was, once it has ended
  const tw=talkWaitName();if(tw&&TK.wait.sent){addSent(tw,TK.wait.sent.text,TK.wait.sent.at,{talk:true,first:true},0);TK.wait.sent=null}if(tw)loadFeed(tw);  // B133: each snapshot also looks for the awaited Talk reply
  render();S.live=true;if(S.needGo)needGo();
}
let lost=0;  /* the banner shows only when no snapshot came for a while, not on every reconnect */
/* F432: the words of the lost-connection bar. closed: Runner Home answers that nothing serves this page (its page-only
   process ended while this page slept); a fetch starts nothing there, a page load does */
function lostDraw(closed){setHTML($('offline'),closed?'<span>The run page is closed</span><button class="btn acc" data-newsrefresh>Reload</button>':"Lost the run page's connection: trying again…")}
async function askClosed(){
  let closed=false;
  try{const r=await fetch(tq('snapshot'));closed=r.status===502&&(await r.json()).closed===true}catch(e){}
  if(lost)lostDraw(closed);
}
/* B838: one stream at a time (ES); heard: when it last said anything, a snapshot or a ping */
let ES=null, heard=Date.now(), dialT=0;
function connect(n=0){
  clearTimeout(dialT);dialT=0;
  if(ES){ES.onmessage=ES.onerror=null;ES.close();ES=null}
  let es;try{es=new EventSource(tq('events'))}catch(e){return poll()}
  ES=es;heard=Date.now();
  const fine=()=>{heard=Date.now();n=0;clearTimeout(lost);lost=0;$('offline').hidden=true;lostDraw(false)};
  es.onmessage=e=>{fine();let s;try{s=JSON.parse(e.data)}catch(x){console.error('events: not a snapshot',x);return}
    try{takeSnap(s)}catch(x){console.error('events: the snapshot did not draw',x)}};
  if(es.addEventListener)es.addEventListener('ping',()=>{if(ES===es)fine()});
  es.onerror=()=>{if(!lost)lost=setTimeout(()=>{$('offline').hidden=false},8000);
    if(es.readyState===2){es.onerror=null;if(ES===es)ES=null;askClosed();dialT=setTimeout(()=>connect(n+1),dialWait(n))}};  // F402b3b
}
async function poll(){try{takeSnap(await (await fetch(tq('snapshot'))).json())}catch(e){}setTimeout(poll,4000)}
async function loadFeed(n){
  if(String(n||'')[0]==='@'||isNew(n))return;  // F137: a chat still starting has no feed yet; F172: nor one not started
  try{const r=await fetch(tq('feed/'+encodeURIComponent(n)));if(r.status>=500)return;  // F402b3b: nothing serves the page for a moment: the chat's words stay
    const f=await r.json();
    const old=S.feeds[n];S.feeds[n]={...f,at:Date.now()};
    const sent=S.sent[n], had=JSON.stringify((sent&&sent.pending)||[]), se=sessionOf(n);
    if(sent){sent.pending=sentStep(sent.pending,f.entries,Date.now(),!!se&&se.state!=='off',!!f.more);keepSent()}  // B154
    const moved=had!==JSON.stringify((sent&&sent.pending)||[]);
    if(typeof obSeen==='function')obSeen(n,f.entries);  // B898
    talkHear(n);  // F93
    if(S.kept&&keptCheck())render(true);  // B177
    if(moved||!old||JSON.stringify(old.entries)!==JSON.stringify(f.entries)||old.out!==f.out)render()}
  catch(e){}
}
setInterval(()=>{if(S.thread&&!document.hidden)loadFeed(S.thread)},2000);
/* B898: a chat started after a new-chat send whose transcript holds its first message is that new chat: its outbox
   entry and the messages waiting on it leave, and its stand-in becomes it */
function obSeen(n,entries){
  const w=S.waitNew;if(!w||!w.ph||w.known.includes(n)||!S.ob.some(x=>'@'+x.cid===w.ph))return false;
  const r=obDelivered(S.ob,entries,w.ph);if(!r.ph)return false;
  obChange(b=>obDelivered(b,entries,w.ph).box);boxMove(r.ph,n);S.waitNew=null;
  if(S.thread===r.ph)open(n,true);else render(true);return true;
}
setInterval(()=>{for(const n of Object.keys(S.sent))if(n!==S.thread&&S.sent[n].pending.length&&!document.hidden)loadFeed(n)},4000);  // B154
setInterval(()=>{const w=talkWaitName(), n=talkName();  // F93; B133: an awaited reply is polled in any view
  if(w)loadFeed(w);else if(n&&!S.thread&&S.view==='talk')loadFeed(n)},2000);
/* B838: a stream that went quiet past two pings, or a page shown again, dials again; the bar shows if no answer in 8 s */
function redial(why){
  if(!ES){if(why==='shown'&&dialT)connect();return}  // waiting out a dial's backoff: shown again, it dials now
  if(!streamRedial(heard,Date.now(),why))return;
  if(!lost)lost=setTimeout(()=>{$('offline').hidden=false},8000);
  connect();
}
setInterval(()=>redial('quiet'),5000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)redial('shown')});
addEventListener('pageshow',e=>{if(e.persisted)redial('shown')});
addEventListener('online',()=>redial('shown'));
/* F207: a new version loads by itself once nothing would be lost or cut off (selfReload); else the popup stays and it
   looks again. Once per page print in this tab (RELOADED_KEY), so it never loops */
const RELOADED_KEY='ar-reloaded';
const holdNow=()=>refreshHold({mic:!!(TK.rec||TK.ear||DK.rec),uploading:Object.values(S.atts).flat().some(a=>!a.path&&!a.err),form:devTyped(),secret:Object.keys(S.f).some(k=>k.startsWith('givesec:')&&S.f[k]),unkept:!keepTyped()});
const SCROLL_KEY='ar-scroll:'+(HOME_PAGE?'home:':'')+(HKEY||document.title);  // F207: the place a refresh left
function selfKeep(){tabStore.set(SCROLL_KEY,JSON.stringify({v:S.view,t:S.thread||'',top:$('body').scrollTop,pin:chatShown()&&!!S.pin}))}
var SELF={down:0,moved:0,back:null,until:0};
for(const t of ['pointerdown','touchstart'])document.addEventListener(t,()=>{SELF.down++},{capture:true,passive:true});
for(const t of ['pointerup','pointercancel','touchend','touchcancel'])document.addEventListener(t,()=>{SELF.down=0;SELF.moved=Date.now()},{capture:true,passive:true});
document.addEventListener('scroll',()=>{SELF.moved=Date.now()},{capture:true,passive:true});
function selfBusy(){
  const a=document.activeElement, sel=window.getSelection&&String(getSelection()||'');
  const anim=document.getAnimations?document.getAnimations().some(x=>x.playState==='running'&&x.effect&&x.effect.getTiming().iterations!==Infinity):false;
  return SELF.down>0||Date.now()-SELF.moved<1500||MO.scroll.size>0||anim||!!S.sheet||!!document.querySelector('dialog[open]')||!!S.drawer||!!S.sure||!!sel
    ||TK.state==='speaking'||!!TK.playing||!!(a&&a!==document.body&&(a.matches('input,textarea,select,[contenteditable]')))||OB.busy;
}
function selfLook(){
  if(SELF.gone)return;
  const news=newsNow(), done=tabStore.get(RELOADED_KEY);
  if(selfReload({news,done,hidden:true})!=='wait')return;  // nothing to load, or done once for this print
  const hold=holdNow(), w=selfReload({news,done,hidden:document.hidden,hold,busy:!hold&&selfBusy()});
  if(w!=='now')return;
  tabStore.set(RELOADED_KEY,news.key);SELF.gone=true;newsRefresh();
}
setInterval(selfLook,1000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)selfLook()});
/* the place a refresh left: the chat's scroll, once its feed is drawn tall enough, within a few seconds */
try{SELF.back=JSON.parse(tabStore.get(SCROLL_KEY)||'null')}catch(e){}
tabStore.set(SCROLL_KEY,'');SELF.until=Date.now()+8000;
function selfBack(){
  const p=SELF.back, b=$('body');if(!p)return;
  if(Date.now()>SELF.until||p.v!==S.view||(p.t||'')!==(S.thread||'')||SELF.down){SELF.back=null;return}
  if(p.pin){S.pin=true;SELF.back=null;return}
  if(b.scrollHeight-b.clientHeight>=p.top){S.pin=false;b.scrollTop=p.top;SELF.back=null}
}
