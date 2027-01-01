let lastPlace=null;
S.at={};S.pin=true;S.last={};S.keys=false;
const chatShown=()=>!S.thread&&S.view==='talk';
/* F189a: press: a press asked for it, so it glides; anything else is at once, but leaves a glide under way to reach the end */
function toEnd(press){const b=$('body');seeRoom();if(press)scrollGlide(b,endOf);else if(!MO.scroll.has(b)&&!(typeof handOn==='function'&&handOn()))b.scrollTop=b.scrollHeight;S.pin=true;seeBar()}
/* B873: the person's own hand on the chat (a finger down, or a wheel in the last 250 ms): nothing else moves its scroll then */
const HAND={down:false,wheel:0};
const handOn=()=>HAND.down||Date.now()-HAND.wheel<250;
document.addEventListener('touchstart',()=>{HAND.down=true},{capture:true,passive:true});
for(const t of ['touchend','touchcancel'])document.addEventListener(t,e=>{if(!e.touches.length)HAND.down=false},{capture:true,passive:true});
document.addEventListener('wheel',()=>{HAND.wheel=Date.now()},{capture:true,passive:true});
/* B873: a glide under way on b that goes to its end (toEnd's), not to a place above it */
const glidesEnd=b=>{const g=MO.scroll.get(b);return !!g&&g.to===endOf};
/* F171: the room Talk's top bar (with a notice's row) and dock take from the chat behind them; and the top bar away or not */
let SEE={top:0,size:'',run:0,away:false};
function seeRoom(){
  if(!chatShown()){if(FD.shown)feedPlace();return}
  const s=document.querySelector('.main').style, bar=$('top').offsetHeight, set=(k,v)=>s.setProperty(k,v+'px');
  set('--seebar',bar);set('--seetop',bar+document.querySelector('.notices').offsetHeight);set('--seedock',$('dock').offsetHeight);
}
function seeBar(){
  if(chatShown())SEE=barAway(SEE,$('body'));else SEE={top:0,size:'',run:0,away:false};
  document.querySelector('.main').classList.toggle('away',SEE.away);
}
/* F150: the one + of a view, at the top right: what it adds is its word */
function plusBtn(){
  const b=(attr,word,title,off)=>`<button class="btn plus" ${attr} title="${title}"${off?' disabled':''}>${I.plus}${word}</button>`;
  if(HOME_PAGE?S.thread||!atAll():S.thread&&(isNew(S.thread)||S.thread[0]==='@'))return '';
  if(S.thread)return b('data-new','Chat','New chat',!!PLUS_HOLD);  // B762: a chat or a slot's session; not one still empty or starting
  return{projects:()=>b('data-addproject','Project','Add a project'),home:()=>b('data-about="new"','Task','Add a task',!!PLUS_HOLD),needs:()=>b('data-about="new"','Task','Add a task',!!PLUS_HOLD),plan:()=>b('data-about="new"','Task','Add a task',!!PLUS_HOLD),
    concepts:()=>b('data-about="newconcept"','Concept','New concept'),
    goals:()=>b('data-goal="open"','Goal','Add a goal'),  // F629
    tools:()=>S.tools&&S.tools.secure?b('data-tool="add"','Tool','Add an SSH machine, login or custom tool'):'',talk:()=>b('data-newtalk','New talk','New Talk chat',!!PLUS_HOLD)}[S.view]?.()||'';
}
/* the top bar: the menu (with its dot, F128), back, the title, Talk's settings, the state pill, the session, and the view's + (F150) */
function topHTML(){
  const n=S.thread, p=runPill(S.snap), x=n&&sessionOf(n);
  return `<button class="icon menu" data-menu aria-label="Menu${S.menuDot?': something needs you':''}">${I.menu}${S.menuDot?'<span class="bdot"></span>':''}</button>${n?`<button class="icon" data-home aria-label="Back">${I.back}</button>`:devBackBtn()}${x&&!isAgent(n)?`<button type="button" class="title" data-chats aria-haspopup="dialog" title="Switch chat"><span class="tt">${esc(threadTitle(n))}</span>${I.chev}</button>`:`<div class="title">${n?`<span class="tt">${esc(threadTitle(n))}</span>`:{talk:'Talk',home:'Home',needs:'Needs you',review:'Review',plan:'Work',history:'Done',concepts:'Concepts',goals:'Goals',tools:'Tools',settings:'Settings',projects:allTitle()}[S.view]}</div>`}${p.text&&!atAll()?`<button class="pill ${p.cls}" data-view="status" data-k="pill" data-roll data-v="${esc(p.text)}" title="The run: open Work at Running now">${esc(p.text)}</button>`:''}${!n&&S.view==='talk'?`<button class="icon" data-sheet="talk" aria-label="Talk settings" title="Talk settings">${I.settings}</button>`:''}${x&&x.link?`<a class="icon" href="${esc(x.link)}" target="_blank" rel="noopener" aria-label="Open its session" title="Open its session">${I.ext}</a>`:''}${plusBtn()}`;
}
function render(force){
  keepPlace();  // B177
  if(typeof chatDraftsLeave==='function')chatDraftsLeave();  // F617 (a test driver may draw without the drafts)
  settingsTrip();  // F204b
  if(!force&&(PD.down||selecting()||MO.vt)){const now=Date.now();PD.since=PD.late?PD.since:now;PD.late=true;if(now-PD.since<HOLD_MS)return}  // but never for long
  PD.late=false;
  markSeen();  // F128
  obHide();
  const n=S.thread, body=$('body'), dockEl=$('dock');
  if(HOME_PAGE){S.thread=null;if(!HKEY||S.view!=='projects')S.view=HKEY?'home':'projects'}
  const place=HOME_PAGE?'home page:'+S.view+(H.tab||'')+(H.dev?':'+H.dev:''):n?'t:'+n:'v:'+S.view+(S.view==='projects'&&H.tab?':'+H.tab+(H.dev?':'+H.dev:''):''), moved=place!==lastPlace, chatOn=!!n||S.view==='talk';
  if(moved&&(lastPlace||talkLate())&&!HOME_PAGE&&chatShown())talkBack();  // B802
  if(!HOME_PAGE&&!chatShown())talkAway();  // B836
  const put=keepScroll(body), had=keysIn(body), hadTop=keysIn($('top')), keep=keepFields(body);
  if(moved)scrollStop(body);
  if(moved&&lastPlace)S.at[lastPlace]=body.scrollTop;
  obDraw();  // F137
  newsDraw();  // F149
  loginDraw();
  offDraw();  // F402b3b
  walkDraw();  // F194b
  setBarDraw();  // F202b
  waitBarDraw();  // F442
  rowSettle();side();sheetDraw();
  if(typeof tabDraw==='function')tabDraw();  // F669: the phone's tab bar
  if(HOME_PAGE){  // F134: Home's own page: All projects, and F150 a project with no run up
    setHTML($('top'),`<button class="icon menu" data-menu aria-label="Menu${S.menuDot?': something needs you':''}">${I.menu}${S.menuDot?'<span class="bdot"></span>':''}</button>${devBackBtn()}<div class="title">${atAll()?allTitle():esc((projectOf(HKEY)||{}).name||HKEY)}</div>${plusBtn()||'<span class="icon"></span>'}`);
    if(moved)body._h=null;
    const ph=projectsHTML(), spot=moved||body._h===ph?null:glideSpot(body);
    if(setHTML(body,ph)){keep();if(moved){body.scrollTop=S.at[place]||0;if(S.live&&lastPlace)viewIn(body)}else{put();enter(body,had);glide(body,body,spot);leaving(body)}loopsInStep(body)}
    pageColor(false);lastPlace=place;dockEl.hidden=true;return;
  }
  const top=$('top'), th=topHTML(), topSpot=moved||top._h===th?null:glideSpot(top);
  if(setHTML(top,th)){enter(top,moved&&lastPlace?keysIn(top):hadTop);glide(top,top,topSpot);loopsInStep(top)}
  let h='',dock='';
  feedDraw(n);  // F114
  if(n){const agent=isAgent(n);h=$('body').hidden?'':feedHTML(n);
    dock=(isNew(n)?'':feedEnd(n)+sessRow(n)+keysRow())+box(agent?`Message ${threadTitle(n)}`:isNew(n)?newPh(S.ctx):`Reply to ${threadTitle(n)}`,'')}  // B895: no hint line under a chat's box
  if(n&&typeof LIM!=='undefined'&&LIM&&typeof FD!=='undefined'&&FD.n===n)dock=chatLimitDock(LIM.screen,dock);  // B900
  else if(S.view==='talk')h=talkHTML();
  else h={home:homeHTML,needs:()=>needsHTML(),review:()=>reviewHTML(),plan:planHTML,history:historyHTML,concepts:conceptsHTML,goals:()=>goalsHTML(),tools:toolsHTML,settings:settingsHTML,projects:projectsHTML}[S.view]();
  const ta=document.querySelector('[data-in]'), focused=ta&&document.activeElement===ta, sel=ta?[ta.selectionStart,ta.selectionEnd]:null;
  const main=document.querySelector('.main');  // F115: a chat looks like the terminal
  main.classList.toggle('term',chatOn);main.style.colorScheme=chatOn&&TERM.mode?TERM.mode:'';main.classList.toggle('see',chatShown());pageColor(chatOn);
  if(typeof talkSplit==='function'&&typeof chats==='function')talkSplit();  // F695
  if(moved){body._h=null;dockEl._h=null}
  const spot=moved||body._h===h?null:glideSpot(body);
  const drew=!n&&S.view==='settings'?settingsDraw(body,h):!n&&S.view==='plan'?planDraw(body,h):!n&&S.view==='history'?histDraw(body,h):setHTML(body,h);
  let drewDock=false;
  if(!n&&S.view==='talk'){  // F124: the mic and the box cross-fade: both stay in the dock
    drewDock=setHTML(dockEl,'<div class="talkdock"><div class="talkmic" id="talkmic"></div><div class="talkbox" id="talkbox"></div></div>');
    setHTML($('talkmic'),talkMic());drewDock=setHTML($('talkbox'),box('Type to Talk',talkFoot()))||drewDock;
    talkDraw();
  }else{drewDock=focused&&dockEl.contains(ta)&&dockEl._h!==dock?dockKeep(dockEl,dock,ta)||setHTML(dockEl,dock):setHTML(dockEl,dock);dockEl.classList.remove('typing')}
  dockEl.hidden=!n&&S.view!=='talk';
  if(moved)seeBar();
  if(!force&&!drew&&!drewDock){lastPlace=place;return}
  const nta=document.querySelector('[data-in]');
  if(nta){const v=focused&&nta!==ta?ta.value:HI.i!==null&&HI.key===boxKey()?histGet(HI.key)[HI.i]||'':store.get(DRAFT_KEY(boxKey()));if(nta.value!==v&&!(focused&&nta===ta))nta.value=v;grow(nta,true);if(focused&&nta!==ta){if(sel)try{nta.setSelectionRange(sel[0],sel[1])}catch(x){}if(nta!==ta)nta.focus({preventScroll:true});if(sel&&(nta.selectionStart!==sel[0]||nta.selectionEnd!==sel[1]))try{nta.setSelectionRange(sel[0],sel[1])}catch(x){}}if(focused)slashShow(nta)}  /* B1214: a box drawn again while typed in takes the typed text (the stored draft may lag a key behind), and its caret after the focus: WebKit puts a script-focused box's caret at the start */  // B119: the menu stays open; B120: so does a recalled message
  if(drew)keep();
  if(moved){
    const follow=lastPlace&&(lastPlace.startsWith('t:@')&&n||lastPlace.startsWith('t:+')&&n&&n[0]==='@');  // a starting chat got its name, a new one started: the same chat
    if(chatShown())toEnd();else{body.scrollTop=S.at[place]||0}
    if(S.live&&lastPlace&&!follow){const was=lastPlace.startsWith('t:');if(n&&was){}else if(n||was)viewSlide(n?'in':'out');else viewIn(body)}  // F206: from chat to chat at once
    if(n)sentFrom(body,had);
    freshWords(body);
  }else if(drew){
    if(chatShown()&&S.pin)toEnd();
    else put();
    enter(body,had);glide(body,body,spot);leaving(body);freshWords(body);sentFrom(body,had);
  }
  if(drew)loopsInStep(body);
  seeBar();
  lastPlace=place;
}
/* B1321: the dock drawn again while its box is typed in (a chat started from Needs you gets its name, its session row,
   its first reply): everything around the box is new, the box itself and its parents stay in the page. WebKit ties
   its keyboard (caret, a word being typed or corrected) to the element: a replaced box takes the caret to the start and
   scrambles the words typed meanwhile. False when the new dock has no box where the old one was: then it is drawn anew */
function dockKeep(el,h,ta){
  const t=document.createElement('template');t.innerHTML=h;
  const fit=(o,n)=>{  // o holds ta; n is its counterpart in the new dock
    if(o!==el&&o.nodeName!==n.nodeName)return false;
    if(o!==ta){const oi=[...o.childNodes].find(c=>c===ta||c.contains&&c.contains(ta)), ni=[...n.childNodes].find(c=>c.nodeType===1&&(c.matches('[data-in]')||c.querySelector('[data-in]')));
      if(!oi||!ni||!fit(oi,ni))return false;
      for(const c of [...o.childNodes])if(c!==oi)c.remove();
      for(const c of [...n.childNodes]){if(c===ni)continue;if(c.compareDocumentPosition(ni)&Node.DOCUMENT_POSITION_FOLLOWING)o.insertBefore(c,oi);else o.appendChild(c)}}
    if(o!==el){for(const at of [...o.attributes])if(!n.hasAttribute(at.name))o.removeAttribute(at.name);for(const at of n.attributes)if(o.getAttribute(at.name)!==at.value)o.setAttribute(at.name,at.value)}
    return true};
  const box=document.createElement('div');box.appendChild(t.content);
  if(!box.querySelector('[data-in]')||!dryFit(el,box,ta))return false;
  fit(el,box);el._h=h;return true;
}
/* B1321: dockKeep's walk without changing anything: the box's parents line up, one for one, in the new dock */
function dryFit(o,n,ta){
  if(o===ta)return n.matches('[data-in]');
  const oi=[...o.childNodes].find(c=>c===ta||c.contains&&c.contains(ta)), ni=[...n.childNodes].find(c=>c.nodeType===1&&(c.matches('[data-in]')||c.querySelector('[data-in]')));
  return !!oi&&!!ni&&oi.nodeName===ni.nodeName&&dryFit(oi,ni,ta);
}
/* F83: Talk follows its newest words until the person scrolls up; it follows a box that grows or a keyboard too */
$('body').addEventListener('scroll',()=>{if(chatShown()){S.pin=typeof glidesEnd==='function'?glidesEnd($('body'))||!MO.scroll.has($('body'))&&atEnd($('body')):MO.scroll.has($('body'))||atEnd($('body'));seeBar()}},{passive:true});
if(window.ResizeObserver)new ResizeObserver(()=>{if(chatShown()&&S.pin)toEnd()}).observe($('body'));
/* B160, F126a: a notice's row comes or goes: the text stays where it was (a pinned chat by the line above) */
let noticeH=0, noticeAt=null;
function noticeRoom(h){const d=h-noticeH, same=noticeAt===lastPlace;noticeH=h;noticeAt=lastPlace;if(d&&same&&!(chatShown()&&S.pin)&&$('body').scrollTop>0)$('body').scrollTop+=d}
if(window.ResizeObserver)new ResizeObserver(()=>{seeRoom();noticeRoom(document.querySelector('.notices').offsetHeight);seeBar()}).observe(document.querySelector('.notices'));
if(window.ResizeObserver){const o=new ResizeObserver(()=>{if(!chatShown()){if(FD.shown)feedPlace();return}if(S.pin)toEnd();else{seeRoom();seeBar()}});o.observe($('top'));o.observe($('dock'));new ResizeObserver(()=>{if(FD.shown)feedPlace()}).observe(document.querySelector('.main'))}
/* B160: the page's own background, behind Safari's bar and the keyboard, is the view's */
let edgeWait=0;
function pageColor(chat){
  document.documentElement.classList.toggle('term',!!chat);
  const c=getComputedStyle(document.body).backgroundColor, m=$('themecolor');if(!m||m.content===c)return;
  const first=!m.content;m.content=c;
  if(!IOS)return;
  for(const e of document.querySelectorAll('.edge'))e.remove();
  clearTimeout(edgeWait);
  /* Safari tints its bars from a fixed layer over the page's edge, and only looks when one comes: a swap in one go is not seen */
  if(!first)edgeWait=setTimeout(()=>{for(const k of ['top','bottom']){const e=document.createElement('div');e.className='edge edge-'+k;document.body.appendChild(e)}},300);
}
/* B160: a phone's keyboard shrinks only the visual viewport (iOS does not shrink dvh) and pans the page, so while it is
   open .app takes the visual viewport's height and place. Not while pinch-zoomed: then the person pans. iOS sends its
   events in any order and late, so for KB_MS after a field is entered or left kbFit() also runs on every frame. */
/* F516: Concepts' History: past concepts whose page is still there, newest first, in a fold closed at first; each row
   grayed (.past), with View and Chat only (no Drop: a history row has no actions) */
function conceptHistoryHTML(cs){  // cs: [concept, its index in S.snap.concepts]
  return conceptHistFold(cs);  // B919: the shared > / v fold (200-history-view.js)
}
/* F551: the chat's terminal takes no keyboard input from the person: a key typed there goes to the Reply box. A click
   and drag still select in it, and Ctrl/Cmd+C (or any Ctrl/Cmd/Alt key) is left to it, so copying works */
function termKeysToBox(){
  let w=null;try{w=FD.frame&&FD.frame.contentWindow;if(!w||w._keysToBox||!w.document)return}catch(e){return}
  w._keysToBox=true;
  const toBox=()=>{const ta=document.querySelector('[data-in]');if(ta){ta.focus({preventScroll:true});return ta}return null};
  w.addEventListener('keydown',e=>{
    if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();try{w.document.activeElement.blur()}catch(_){}window.focus();return}  // Esc never reaches the agent: it only leaves for normal mode
    if(e.ctrlKey||e.metaKey||e.altKey||['Shift','Control','Meta','Alt','CapsLock'].includes(e.key))return;
    e.preventDefault();e.stopImmediatePropagation();
    const ta=toBox();if(!ta)return;
    if(e.key.length===1){const a=ta.selectionStart,b=ta.selectionEnd;ta.setRangeText(e.key,a,b,'end');ta.dispatchEvent(new Event('input',{bubbles:true}))}
  },true);
  for(const t of ['compositionstart','paste','drop'])w.addEventListener(t,e=>{
    const d=e.clipboardData||e.dataTransfer, x=d?d.getData('text/plain'):'';
    e.preventDefault();e.stopImmediatePropagation();const ta=toBox();
    if(ta&&x){ta.setRangeText(x,ta.selectionStart,ta.selectionEnd,'end');ta.dispatchEvent(new Event('input',{bubbles:true}))}
  },true);
}
setInterval(termKeysToBox,500);
/* B895: the frame's look is set before its terminal is made, so xterm keeps ttyd's grey until a redraw (a scroll): once
   the terminal is there, its look is put on it again, and each time the frame is resized */
function termLook(){
  let w=null;try{w=FD.frame&&FD.frame.contentWindow;if(!w||!w.term||!w.arLook)return}catch(e){return}
  if(w.term._arLooked)return;w.term._arLooked=true;
  try{w.arLook();w.addEventListener('resize',()=>{try{w.arLook()}catch(_){}})}catch(e){}
}
setInterval(termLook,100);
/* B900: the chat terminal's last lines, read every second: a usage limit coming or going redraws the dock */
var LIM={screen:'',on:''};  // var: a render before this line sees it undefined, not a TDZ error
function termLimit(){
  let s='';try{const w=FD.frame&&FD.frame.contentWindow, b=w&&w.term&&w.term.buffer&&w.term.buffer.active;
    if(b){const end=b.baseY+b.cursorY+1, out=[];for(let i=Math.max(0,end-12);i<end;i++){const l=b.getLine(i);if(l)out.push(l.translateToString(true))}s=out.join('\n')}}catch(e){}
  const l=chatLimit(s), on=l?l.line:'';LIM.screen=s;  // a new resume time redraws too
  if(on!==LIM.on){LIM.on=on;render(true)}
}
setInterval(termLimit,1000);
/* F870a: the Needs you view opens a tapped card in the same need sheet as Home (F702's opening in place is gone) */
/* F695: a chat on a wide screen is list and detail too: the chats' list in a column of its own on the left of the main
   column, the open chat on the right. The main column itself gets narrower, so the session frame (feedPlace, feedRoom)
   follows it with no change of its own. A phone keeps one column: the width is CSS's (@container) */
function talkSplitHTML(){
  const rows=chats().map(s=>`<button class="thread ${S.thread===s.name?'on':''}" data-thread="${esc(s.name)}"><span class="t"><span class="tt">${esc(chatTitle(s))}</span></span></button>`).join('');
  return `<div class="shead">Chats</div>${rows||'<div class="none">No chats yet</div>'}`;
}
function talkSplit(){
  // F705: off: the sidebar already lists the chats, so a second Chats column only repeated it
  const app=$('app'), on=false;
  let el=$('talklist');
  if(!el){el=document.createElement('nav');el.id='talklist';el.className='talklist';el.setAttribute('aria-label','Chats');document.querySelector('.shell').appendChild(el)}
  app.classList.toggle('talksplit',on);
  if(on){const h=talkSplitHTML();if(el._h!==h){el._h=h;el.innerHTML=h}}
}
/* B1337: the Lab row, only where Runner Home lists agent-lab. B1310: its Open runs agent-lab open on the agent-lab
   project (its run's /lab/open) and lands on the lab's https tailnet address, in a new tab */
const labProject=()=>HB&&typeof projectsNow==='function'?projectsNow().find(p=>p.key==='agent-lab'||/(^|\/)agent-lab\/?$/.test(String(p.root||''))):null;
const labOpenHref=key=>HB+'p/'+encodeURIComponent(key)+'/lab/open?t='+encodeURIComponent(T||'');
const labHTML=()=>{const p=labProject();return p?card(`<div class="row setline"><span class="grow"><b>Lab</b><div class="small">Try changes to the page live and ask for them in a chat, in the agent-lab project.</div></span><a class="btn" href="${esc(labOpenHref(p.key))}" target="_blank" rel="noopener">Open</a></div>`,'','data-k="lab"'):''};
