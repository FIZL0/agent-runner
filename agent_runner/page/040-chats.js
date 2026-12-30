/* --- drawing ----------------------------------------------------------------------------------------------- */
let DR=null;  // F133: a pinned chat's row being dragged (its pointer, where it started, whether the drag is on)
/* F201: the Chats rows as shown: no row moves while a chat's name is edited (ROWS, the names as last drawn) */
let ROWS=null;
const sideRows=()=>chatPlaces(chatForce(shownChats(),S.snap.chat_put_quiet,S.snap.chat_put_up,chatPins()),standRows(),chatPins(),ROWS,S.ren);
const pressHeld=()=>!!PD.row&&Date.now()-PD.row<HOLD_MS;  // a press on a chat's row
/* Lazyrunner on a wide window: the sidebar's rows by use: Home, LAZY_NAV, then Chats
   (folded until pressed or c/9; kept per browser; F841: at the bottom). A narrow window's drawer keeps the Standard order. The keys: LAZY_PANELS (189-lazy.js), in this order */
const LAZY_NAV=['plan','needs','review','concepts','goals','tools','settings'];
const lazySide=()=>typeof document!=='undefined'&&!!document.documentElement?.classList?.contains?.('lazy')&&$('app').clientWidth>=760;
function chatsOpen(){return store.get('chatsOpen')==='1'}
function chatsFlip(){store.set('chatsOpen',chatsOpen()?'':'1');render(true);$('sidein').querySelector('[data-chatsfold]')?.focus({preventScroll:true})}
const chatsHead=(n,fold,due)=>`<button class="ni" data-chatsfold aria-expanded="${!fold}"><span class="chev">${I.chev}</span>Chats${fold&&n?` (${n})`:''}${due?'<span class="bdot" role="img" aria-label="a chat needs your reply" title="a chat needs your reply"></span>':''}</button>`;
function side(){
  if(DR&&(DR.on||DR.ready&&DR.hold))return;  // F133: a redraw would drop the row from under the finger
  if(pressHeld()){PD.late=true;PD.since=PD.row;return}  // F201: drawn once the press ends
  const needs=S.snap.needs.length+(S.snap.chat_needs||[]).length, use=usageOf(S.snap.status), cn=(S.snap.concepts||[]).filter(c=>!c.history&&!c.building).length;  /* F516, B951: History rows and approved concepts being built wait for nothing */
  const count={needs:needsCount(),concepts:cn,review:typeof reviewCount==='function'?reviewCount():0};  // F669: Needs you counts the concepts to pick too, once each; F689: on its own row; F733d: Review its changes
  if(typeof slotBadge==='function'&&typeof slots==='function')count.plan=slotBadge(S.snap,slots().filter(s=>s.state!=='merging'&&s.task).length);  // F686: Work's slot count
  const cs=chats(), ws=working_();
  S.sel=S.sel.filter(n=>cs.some(c=>c.name===n)||responses().some(r=>r.name===n));  // F118; B1011: a task window stays picked: a picked chat that ended elsewhere leaves the pick
  const due0=homeNeeds()+H.alerts.length;
  if(atAll()){S.menuDot=!!due0;sideShow(allSide(),'all');return}  // F150
  if(HOME_PAGE){S.menuDot=!!due0;sideShow(offSide(),'in');return}  // F134: no run behind it
  if((S.standGone||[]).length&&(S.came||[]).length)setTimeout(standLate);  // B1109
  const g=sideRows(), un=unsentOf(g), due=needsCount()||cn;S.menuDot=!!due;  // F128: the phone's menu button gets a dot
  ROWS={top:g.top.map(x=>x.name),quiet:g.quiet.map(x=>x.name)};S.rowKeys=chatKeysAdd(S.rowKeys,S.came);S.came=(S.came||[]).filter(x=>!sessionOf(x.name));
  const lz=lazySide(), fold=lz&&!chatsOpen(), kept=x=>!fold||x.name===S.thread||x.name===S.ren;  // folded, the open chat's row stays
  const quietRow=x=>x.response?responseRow(x):answerNewRow(unsentRow(sideRow(x,true),x,un),x,S.answerChats);
  const chatsPart=`<div class="shead row">${lz?chatsHead(g.top.length+g.quiet.length,fold,fold&&g.top.some(x=>!kept(x)&&!x.stand&&replyDue(x))):'<span>Chats</span>'}<button class="shadd" data-new title="New chat">${I.plus}Chat</button></div>${fold&&(S.view!=='talk'||S.thread)?'':`<div class="nav">${navOf(['talk']).map(navBtn(count)).join('')}</div>`}${chatBar()}${fold?'':chatFindField()}${!fold&&chatFindWant()?chatFindRows():`${fold||cs.length||g.quiet.length||(S.drafts||[]).length?'':'<div class="none">No chats yet</div>'}${chatDraftRows(S.drafts).map(draftRow).join('')}${g.top.filter(kept).map(x=>standDel(unsentRow(sideRow(x),x,un),x)).join('')}${fold?g.quiet.filter(kept).map(quietRow).join(''):quietHTML(g.quiet,quietRow,'qline')}`}`;  // F873: words in Find a chat show its hits instead; F841: Lazyrunner draws Chats at the bottom, after LAZY_NAV
  sideShow(`${allRow()}
   <div class="nav">${lz?navOf(['home']).map(navBtn(count)).join(''):navOf(NAV_TOP).map(navBtn(count)).join('')+navOf(NAV_FOOT).map(navBtn(count)).join('')}</div>
   ${lz?`<div class="nav">${navOf(LAZY_NAV).map(navBtn(count)).join('')}</div>`:''}${chatsPart}<div class="shead">Agents working</div>${ws.length?ws.map(s=>`<button class="thread ${S.thread===s.name?'on':''}" data-thread="${esc(s.name)}" data-k="ag:${esc(s.name)}"><span class="livedot"></span><span class="t"><span class="tt">${esc(s.title||s.task)}</span></span></button>`).join(''):'<div class="none">None right now</div>'}
   <div class="me"><div class="av">${esc((S.snap.machine||'?').charAt(0).toUpperCase())}</div><div class="grow"><span class="ell">${esc(S.snap.machine||'this machine')}</span><div class="sub">${S.snap.up===false?'no run is up':`${S.snap.slots||0} at once`}${use?` · usage ${esc(use)}`:''}</div></div></div>${runnerVer()}`,'in');
}
/* F748: the chats whose box keeps unsent text, and a row marked Draft when its chat is one */
const unsentOf=g=>{if(typeof DRAFT_KEY!=='function'||typeof store==='undefined'||typeof chatUnsentNames!=='function')return[];const rows=g.top.concat(g.quiet).filter(x=>!x.stand&&!x.response), t={};for(const x of rows)t[x.name]=store.get(DRAFT_KEY(x.name))||'';return chatUnsentNames(rows,t)};
const unsentRow=(h,x,un)=>un.includes(x.name)?chatUnsentMark(h):h;
/* F669: Needs you's one count: its items, the chats' questions, and the concepts to pick with no item of their own */
const needsCount=()=>S.snap.needs.length+(S.snap.chat_needs||[]).length+(S.snap.concepts||[]).filter(c=>!c.history&&!c.building&&!S.snap.needs.some(n=>n.id===c.id)).length+(typeof reviewCount==='function'&&reviewCount()?1:0);  // F733d: the review line counts once
/* F669: one sidebar row of a view, with its count (count: {view: n}) */
const navBtn=count=>([k,l])=>`<button class="ni ${!S.thread&&S.view===k?'on':''}" data-view="${k}">${I[k]||''}${l}${count[k]?`<span class="n" data-k="n:${k}" data-roll data-v="${count[k]}">${count[k]}</span>`:''}</button>`;
/* F507: chats dragged into Quiet or out of it: shown at once, then kept by the run (chat_order) for every page */
function saveQuiet(names,to){
  const was=ROWS||{top:[],quiet:[]}, s=S.snap, put=chatDrop(was,names,to,{quiet:s.chat_put_quiet,up:s.chat_put_up,pins:chatPins()});
  if(!put)return false;
  s.chat_put_quiet=put.quiet;s.chat_put_up=put.up;s.chat_pins=put.pins;S.sel=[];render(true);
  act('chat_order',put);return true;
}
/* F664: the Quiet group folds under its heading (folded by default; open or folded kept per browser); folded, the heading
   shows the count. The heading keeps class qline, so a dragged chat dropped on it still goes Quiet (185-mic.js). */
function quietOpen(){return store.get('quietOpen')==='1'}
function quietFlip(){store.set('quietOpen',quietOpen()?'':'1')}
function quietHTML(rows,draw,cls){
  if(!rows.length)return'';const open=quietOpen();
  return `<button class="${cls} qfold" data-quietfold aria-expanded="${open}"><span class="chev">${I.chev}</span>Older chats${open?'':` (${rows.length})`}${cls==='sec'?'<span class="ln"></span>':''}</button>${open?rows.map(draw).join(''):''}`;
}
/* F471: the agent-runner version the run is on, a muted line ('' from an older run) */
const runnerVer=(c='runver')=>S.snap&&S.snap.version?`<div class="${c}">agent-runner ${esc(S.snap.version)}${S.snap.latest?` · ${esc(S.snap.latest)} is out`:''}</div>`:'';
/* F425b: a sent response's row in Quiet: opening it starts no chat */
const responseRow=x=>`<div class="crow quiet response" data-k="chat:${esc(x.name)}"><button class="thread ${S.thread===x.name?'on':''}${S.sel.includes(x.name)?' sel':''}" data-thread="${esc(x.name)}"><span class="t"><span class="tt">${esc(x.label)}</span></span>${responseNew(x)}</button></div>`;
/* B1109: a starting chat's row gets its delete button (above the sidebar-redraw comment: test harnesses slice side()'s helpers up to it) */
function standDel(h,x){return x.stand?h.replace(/<\/div>$/,`<button class="del stand" data-standdel="${esc(x.name)}" aria-label="Delete this chat" title="Delete this chat">${I.trash}</button></div>`):h}
/* the sidebar drawn again only when it changed, its scroll and a name being typed kept */
function sideHTML(h,still){const box=$('side'), el=$('sidein'), new_=el._h!==h&&!still, spot=new_?glideSpot(el):null, had=new_?keysIn(el):null, put=keepScroll(box), f=keepFields(el);if(setHTML(el,h)){f();put();if(had)enter(el,had);glide(box,el,spot);loopsInStep(el);const t=el.querySelector('[data-f="ren"]');if(t&&S.renFocus){S.renFocus=false;kbReveal(t,true);kbFocus(t);t.select()}}}
/* B1109: a chat still starting ('@cid' in the outbox, or a cN no snapshot lists yet) has a delete button of its own.
   standDrop: what deleting one leaves: the outbox without its first message and anything queued to it (none of it is
   sent), S.came without its row, and end: the chats the run already started that are to be ended (delete_chats). */
function standDrop(ob,came,n){
  if(n[0]==='@')return{ob:obDrop(ob,n.slice(1)),came:came||[],end:[]};
  return{ob:(ob||[]).filter(x=>obTo(x)!==n),came:(came||[]).filter(x=>x.name!==n),end:[n]};
}
/* B1109: a delete of a starting chat whose first message is already on its way: once the run names the chat (S.came),
   it is ended too */
function standGo(n){
  if(n[0]==='@'&&OB.at===n.slice(1))S.standGone=(S.standGone||[]).concat([n]);
  obLoad();const d=standDrop(S.ob,S.came,n);obChange(()=>d.ob);S.came=d.came;
  if(S.thread===n){S.thread=null;S.ctx=null}
  if(d.end.length)act('delete_chats',{names:d.end});
  render(true);
}
function standLate(){
  const late=(S.came||[]).filter(x=>(S.standGone||[]).includes(x.was));
  for(const x of late){S.standGone=S.standGone.filter(w=>w!==x.was);standGo(x.name)}
}
document.addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('[data-standdel]');if(!x)return;e.preventDefault();e.stopPropagation();standGo(x.dataset.standdel)},true);
