/* --- F194b: the example project's walkthrough (walkStep and the rest in the logic script), and Home's offer of it. Only
   where the server says the project is the example one. Where the person is, or that they skipped it, is kept per browser */
const walkKey=key=>'ar-walk:'+key, EX={busy:false,err:''};
const PLAY_STEPS=['start','session','needs','land'], playKey=key=>'ar-walkplay:'+key;  // F628
let PL={on:false,t0:0,ans:null,timer:0};
let WK={key:null,st:null};
const walkIn=()=>HOME_PAGE?!!HKEY&&!!(projectOf(HKEY)||{}).example:S.snap.example===true;
function walkState(){
  const key=HKEY||S.snap.project||'';
  if(WK.key!==key)WK={key,st:walkParse(store.get(walkKey(key)))};
  return WK.st;
}
function walkSet(st){walkState();WK.st=st;store.set(walkKey(WK.key),JSON.stringify(st))}
function walkCtx(){
  const p=HOME_PAGE&&projectOf(HKEY)||{};
  return{off:HOME_PAGE,up:HOME_PAGE?!!p.starting||(p.state||'off')!=='off':S.snap.up!==false,working:HOME_PAGE?0:working_().length,
    needs:HOME_PAGE?p.needs||0:S.snap.needs.length,landed:(HOME_PAGE?p.landed||[]:S.snap.lately||[]).length,home:!!HB};
}
/* the step to draw, or null: never in another project or in a chat; in All projects only the one about adding a project */
function walkNow(){
  if(!walkIn()||S.thread||S.view==='talk')return null;
  const st=walkState();
  return st.off||atAll()&&st.at!=='own'?null:walkStep(st.at,walkCtx());
}
const walkThere=s=>!s.view||HOME_PAGE||S.view===s.view||!!PL.on&&PLAY_STEPS.includes(s.id);
const walkRow=()=>walkIn()?`<div class="nav"><button class="ni" data-walk="again">${I.ask}Walkthrough</button></div>`:'';
function walkDraw(){
  const el=$('walk'), s=walkNow(), had=keysIn(el), p=playNow();el.hidden=!s&&!p;
  if(p&&p.over&&PL.timer){clearInterval(PL.timer);PL.timer=0;playDone()}
  if(setHTML(el,(p?playHTML(p):'')+(s?playCard(s,p):''))&&S.live)enter(el,had);
  if(s||document.querySelector('[data-walkat]'))requestAnimationFrame(walkPoint);  // once the view is drawn
}
function walkOnScreen(el){const r=el.getBoundingClientRect();return r.width>0&&r.right>0&&r.left<innerWidth&&getComputedStyle(el).visibility!=='hidden'&&!el.closest('.gone0,.sghost')}
function walkTargets(s){
  if(PL.on&&PLAY_STEPS.includes(s.id))return[...document.querySelectorAll(`#walk [data-playat="${s.id}"]`)].slice(0,s.id==='session'?2:1);  // F628: what the playback shows
  if(!walkThere(s))return[];
  for(const at of s.at){
    const all=at.startsWith('sec:')?[...document.querySelectorAll('#body .sec')].filter(x=>x.textContent.startsWith(at.slice(4))):[...document.querySelectorAll(at)];
    const l=all.filter(walkOnScreen);if(l.length)return l.slice(0,s.many||1);
  }
  return[];
}
function walkPoint(){
  const s=walkNow(), l=s?walkTargets(s):[];
  for(const x of document.querySelectorAll('[data-walkat]'))if(!l.includes(x))x.removeAttribute('data-walkat');
  for(const x of l)x.setAttribute('data-walkat','');
  return l;
}
/* a press moved to a step: its view, with the thing on screen; it glides there inside one view */
function walkShow(keys){
  const s=walkNow();if(!s)return render(true);
  const same=walkThere(s)&&!S.thread;
  if(same){S.drawer=false;render(true)}else goView(s.view);
  const l=walkPoint(), b=$('body');
  if(l.length&&b.contains(l[0])){
    const r=l[0].getBoundingClientRect(), box=b.getBoundingClientRect(), y=r.top-flying(l[0])-box.top;
    if(y<8||y+r.height>b.clientHeight-8){const to=Math.max(0,b.scrollTop+y-Math.max(12,(b.clientHeight-r.height)/2));if(same)scrollGlide(b,to);else b.scrollTop=to}
  }
  if(keys){const t=$('walk').querySelector('[data-walk="next"],[data-addproject],[data-walk="done"]');if(t)t.focus({preventScroll:true})}
}
async function tryExample(){
  if(EX.busy)return;
  EX.busy=true;EX.err='';render(true);
  const d=await homePost('example',{});EX.busy=false;
  if(!d.ok||!d.key){EX.err=d.out||'It was not made.';render(true);return}
  if(d.made)store.set(walkKey(d.key),'');  // a new copy starts its walkthrough again
  location.href=projectLink(HB,d.key,T)+'#home';
}
document.addEventListener('click',e=>{
  if(e.target.closest('[data-example]')){tryExample();return}
  const x=e.target.closest('[data-walk]');if(!x)return;
  const how=x.dataset.walk;
  if(how!=='show')walkSet(walkMove(walkState(),how));
  if(how==='skip'||how==='done'){render(true);toast('The walkthrough stays in the menu');return}
  if(how==='again'&&(atAll()||S.thread||S.view==='talk')){goView('home')}
  walkShow(!e.detail);
});
addEventListener('storage',e=>{if(e.key&&e.key===walkKey(WK.key)){WK.key=null;render(true)}});
/* --- F628 (concept K36 option A): Start run on the example project plays back a recorded run (WALK_PLAY) under the view,
   until it was played once: no agent starts, no usage is spent. The walkthrough's cards wait for their moment in it */
function playNow(){return PL.on?playAt(WALK_PLAY,(Date.now()-PL.t0)/1000,PL.ans):null}
function playCard(s,p){
  if(!p||!PLAY_STEPS.includes(s.id))return walkHTML(s,walkCtx(),walkThere(s));
  const w=WALK_STEPS.find(x=>x.id===s.id)||{};
  return walkHTML({...s,text:[s.id==='start'?'':w.text,playSay(s.id,p)].filter(Boolean).join(' ')},walkCtx(),true);
}
const playKey_=()=>playKey(HKEY||S.snap.project||'');
/* a press of Start run that plays back instead: the example project, no run up, not played yet */
function playTakes(x){
  if(PL.on||!walkIn()||store.get(playKey_()))return false;
  if(x.dataset.pact==='start')return HOME_PAGE&&x.dataset.pkey===HKEY&&!walkCtx().up;
  return x.dataset.ctl==='start'&&!HOME_PAGE&&S.snap.up===false;
}
function playStart(){
  PL={on:true,t0:Date.now(),ans:null,timer:setInterval(walkDraw,1000)};
  walkSet({at:'start',off:false});render(true);
}
function playDone(){store.set(playKey_(),'1')}
function playEnd(){
  if(PL.timer)clearInterval(PL.timer);
  PL={on:false,t0:0,ans:null,timer:0};playDone();render(true);toast('Start run now starts a real run');
}
document.addEventListener('click',e=>{
  const x=e.target.closest&&e.target.closest('[data-pact="start"],[data-ctl="start"]');
  if(x&&playTakes(x)){e.preventDefault();e.stopPropagation();playStart();return}
  if(x&&PL.on){if(PL.timer)clearInterval(PL.timer);PL={on:false,t0:0,ans:null,timer:0};playDone()}  // a real start: the playback goes
  const a=e.target.closest&&e.target.closest('[data-playanswer]');
  if(a&&PL.on&&!PL.ans){PL.ans={at:(Date.now()-PL.t0)/1000,pick:a.dataset.playanswer};walkDraw();return}
  if(e.target.closest&&e.target.closest('[data-play]'))playEnd();
},true);
/* F667: after the mode changes on the Behaviour tab, the settings that mode recommends, each with its why; a key set by
   hand below stays as it is. OK closes it (data-modeoffer) */
function modeOfferHTML(m,all){
  const hand=(all||[]).filter(k=>k.source&&k.source!=='default').map(k=>settingId(k));
  const x=WALK_MODES.find(o=>o.mode===m);if(!x)return '';
  const rows=modeOffer(m,hand).map(k=>`<div class="small" data-k="modeoffer:${esc(k.key)}"><b>${esc(k.key)} = ${esc(JSON.stringify(k.value))}</b>: ${esc(k.why)}${k.own?' <span class="tag">set by hand: stays</span>':''}</div>`).join('');
  return `<div class="srow" data-k="modeoffer"><div><b>${esc(x.name)}</b> <span class="small">for ${esc(x.for)}</span></div>${rows||'<div class="small">It recommends the defaults: nothing to change.</div>'}<div class="small">Change any of them in its row below.</div><div class="btns"><button class="btn" data-modeoffer>OK</button></div></div>`;
}
