/* F406g: the provider's name and model of a chat on the harness loop ('' for another), or of a new one */
const modelOf=n=>/^c\d+$/.test(n||'')?(sessionOf(n)||{}).model||(FD.n===n&&FD.live&&FD.live.harness?S.snap.chat_model||'Model':''):isAgent(n)&&n?'':S.snap.chat_model||'';
/* the row above the box: what there is to say, each a sheet; a menu or a question on the screen has the key row in its place, not with an open question card */
const sessUp=n=>{const st=feedNow(n);return st==='session'||st==='loading'&&sessionOf(n)};
function sessRow(n){
  if(!sessUp(n))return QN.mark.has(n)?questionCard(n):'';  // F192a2: what is sent is still about it; F206a: there from the first frame, so what stands over it does not move
  const tc=typeof chatTaskCard==='function'?chatTaskCard(n):'', tchip0=tc.startsWith('<button')?tc:'';  // F685: minimized, the task card is a chip on this row
  const model=modelOf(n), q=questionCard(n), cc=q?'':closedCard(n), cchip=cc.startsWith('<button')?cc:'', tchip=tchip0+cchip, ask=(tchip0?'':tc)+(q||(cchip?'':cc));  // F758: a closed card only with none open; B1242: minimized, it is a chip on this row; F450: the task card stands over the question; a test's slice may leave it out
  if(!model&&FD.foot===null&&FD.whole)return ask+(tchip?`<div class="schips" role="group" aria-label="The session">${tchip}</div>`:'')+(TOUCH()&&!keysShown()&&!keysCard()?keyButtons():'');
  const w=sessWorks(n), icon={work:'<span class="livedot"></span>',update:'<span class="bdot"></span>'};
  setTimeout(slimDraw,0);
  return ask+`<div class="schips" role="group" aria-label="The session">${tchip}${sessionChips({foot:FD.foot,live:FD.live,working:w,model}).map(c=>`<button type="button" class="chip${c.key==='update'?' up':''}" data-sheet="${c.key==='mode'?'sessmode':'sess'+c.key}">${icon[c.key]||''}${c.key==='work'?'<span data-workfor>Working</span>':esc(c.label)}</button>`).join('')}</div>`;
}
const sessTasks=kind=>((FD.live||{}).tasks||[]).filter(t=>t.kind===kind);
/* F450: the task card of chat n (096-chattask.logic.js): the tasks it is about or queued, from /live; minimized per chat in
   the browser (the latest 100), as the question card is */
const TMIN_KEY='ar-tmin'+(HKEY?':'+HKEY:'');
const chatTaskMin=()=>{try{const l=JSON.parse(store.get(TMIN_KEY)||'[]');return Array.isArray(l)?l.filter(x=>typeof x==='string'):[]}catch(e){return[]}};
function chatTaskCard(n){
  const l=chatTaskLive(n);if(!l||!(l.about||[]).length)return '';  // B1021: before /live, what was kept of it
  const rows=chatTaskRows(l.about,(S.snap.queue||[]).concat(S.snap.shelved||[]));if(!rows.length)return '';
  if(chatTaskGone(chatTaskGoneOf()[n],rows))return '';  // F585: closed with ✕, until its tasks change
  // F584a: first shown now: a render after TASK_CARD_AUTO minimizes it, unless the person opened it
  // B1077: it never folds while the chat is open (the session above would move): TASK_CARD_AUTO after it first showed it
  // counts as folded, and the next open draws it so from the first paint (B1021)
  if(TSAW.get(n)!==(FD.opens||0)){const old=chatTaskShown(n);TSAW.set(n,FD.opens||0);TSEEN.set(n,old?Date.now()-TASK_CARD_AUTO:Infinity);if(!old)setTimeout(()=>chatTaskWasSet(n,{shown:true}),TASK_CARD_AUTO)}
  return chatTaskHTML(n,rows,chatTaskMinNow(chatTaskMin().includes(n),TOPEN.has(n),TSEEN.get(n),Date.now()),S.snap.kinds,S.snap.sessions,S.taskOpen.chat);
}
const TSEEN=new Map(), TOPEN=new Set(), TSAW=new Map();  // TSAW: the open (FD.opens) each card was last drawn in
/* F585: the closed task cards, per chat the tasks they showed (chatTaskSig), in the browser */
const TGONE_KEY='ar-tgone'+(HKEY?':'+HKEY:'');
const chatTaskGoneOf=()=>{try{const o=JSON.parse(store.get(TGONE_KEY)||'{}');return o&&typeof o==='object'&&!Array.isArray(o)?o:{}}catch(e){return{}}};
document.addEventListener('click',e=>{
  const el=e.target.closest&&e.target.closest('[data-tgone]');if(!el)return;
  const n=el.dataset.tgone, l=FD.n===n&&FD.live;if(!l)return;
  const o=chatTaskGoneOf();delete o[n];o[n]=chatTaskSig(chatTaskRows(l.about,(S.snap.queue||[]).concat(S.snap.shelved||[])));
  store.set(TGONE_KEY,JSON.stringify(Object.fromEntries(Object.entries(o).slice(-100))));dockDraw();
});
document.addEventListener('click',e=>{
  const el=e.target.closest&&!e.target.closest('.pclose')&&e.target.closest('[data-tmin],[data-tshow]');if(!el)return;
  const n=el.dataset.tmin||el.dataset.tshow, l=chatTaskMin().filter(x=>x!==n);
  if(el.dataset.tmin)l.push(n);else TOPEN.add(n);
  store.set(TMIN_KEY,JSON.stringify(l.slice(-100)));FD.give=0;dockDraw();
});
const taskWhen=t=>t.running?`running${t.at?' '+forWords(Date.now()/1000-t.at).replace(/ \d+s$/,''):''}`:'done';
const sessIdle=()=>!!(FD.live&&FD.live.status==='idle');
/* typing into the session, one step at a time: each waits for what the screen then says */
const sessType=x=>{const t=feedTerm();if(t)t.input(x,true);return!!t};
async function sessWait(ok,ms){for(const end=Date.now()+ms;Date.now()<end;){const t=feedTerm(), l=t?feedLines(t):[];const got=ok(l);if(got)return got;await new Promise(r=>setTimeout(r,60))}return null}
const promptOf=l=>{const f=feedFoot(l,()=>true);return f&&!f.bash?f:null};
async function setMode(key){
  if(FD.task)return;
  const label=FEED_MODES.find(m=>m[0]===key)[1], n=FD.n, now=l=>{const f=promptOf(l);return f&&f.mode};
  if(!FD.foot||!FD.foot.mode)return toast('Its mode cannot be read off the window now',true);
  FD.task='mode';
  try{
    for(let i=0,at=FD.foot.mode;at!==key;i++){
      if(i>6||FD.n!==n||!sessType('\x1b[Z'))return toast(`The session did not go to ${label}`,true);
      const was=at;at=await sessWait(l=>{const m=now(l);return m&&m!==was&&m},2000);
      if(!at)return toast(`The session did not go to ${label}`,true);
    }
    toast(`Mode: ${label}`);
  }finally{FD.task=''}
}
/* Stop on a shell, Open on an agent: through the agent CLI's own list (/tasks). The message box is never used */
async function sessTask(t,what){
  const n=FD.n, no=why=>toast(`${what==='stop'?'Not stopped':'Not opened'}: ${why}`,true);
  if(FD.task)return;
  if(!FD.foot||FD.foot.text||FD.foot.bash)return no('its prompt is not free');
  const same=x=>t.name.startsWith(x.name)||x.name.startsWith(t.name), open=l=>l.some(x=>/x to stop|to select|Esc to close/i.test(x));
  const away=async()=>{for(let i=0;i<3;i++){const t2=feedTerm();if(!t2||promptOf(feedLines(t2)))return;sessType('\x1b');await sessWait(promptOf,900)}};
  FD.task=what;
  try{
    sessType('/tasks');await sessWait(l=>{const f=feedFoot(l,()=>false);return f&&/\/tasks/.test(f.text)},2000);sessType('\r');
    if(!await sessWait(open,4000)){await away();return no('its list did not open')}
    let lines=feedLines(feedTerm()), rows=taskLines(lines);
    if(!rows.length&&!lines.some(l=>l.includes(t.name.slice(0,24)))){await away();return no('it is not in its list')}
    if(rows.length){
      const like=rows.filter(same), mine=like.find(x=>x.running)||like[0];
      if(!mine||like.filter(x=>x.running).length>1){await away();return no(mine?'more than one has that name':'it is not in its list')}
      for(let i=0;i<30;i++){
        rows=taskLines(feedLines(feedTerm()));const on=rows.findIndex(x=>x.on), to=rows.findIndex(x=>same(x)&&x.running===mine.running);
        if(to<0||on<0){await away();return no('it is not in its list')}
        if(on===to)break;
        sessType(on<to?'\x1b[B':'\x1b[A');await sessWait(l=>taskLines(l).findIndex(x=>x.on)!==on,900);
        if(i===29||FD.n!==n){await away();return no('its list did not move')}
      }
      if(what==='open'){sessType('\r');return}
    }else if(what==='open')return;
    sessType('x');
    const done=await sessWait(l=>promptOf(l)||!taskLines(l).some(x=>same(x)&&x.running)&&l.some(x=>/Background|No tasks/.test(x)),4000);
    await away();liveLoad();
    if(done)toast('Stopped');else no('it still runs');
  }finally{FD.task=''}
}
