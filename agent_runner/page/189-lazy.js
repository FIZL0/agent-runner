/* --- F473: lazyrunner, the keyboard-first layout (concept K23), and the UI settings (theme, layout, key bar) ----------
   Hard rule: lazyrunner is only a CSS layout (189-lazy.css) and this key layer over the page's own sidebar and views.
   It draws no view or panel of its own: a key presses the button the page already has. tests/test_lazy.py checks it.
   In a narrow window (under 760px) the page keeps the Standard layout with its sidebar drawer, and the keys still work (B971). */
const UI_KEY='ui:look';
/* the panels: the key, what it opens (a sidebar view, 'sessions': the sidebar's chats and agents, or 'projects': All
   projects, the Overview and Devices), its name. The numbers run down the sidebar as side() draws it (Home,
   LAZY_NAV, then Chats at the bottom: F841); 0 is All projects */
const LAZY_PANELS=[['1','home','Home'],['2','plan','Work'],['3','needs','Needs you'],['4','review','Review'],
  ['5','concepts','Concepts'],['6','goals','Goals'],['7','tools','Tools'],['8','settings','Settings'],['9','sessions','Chats'],['0','projects','All projects']];
/* a panel's letter, shown on its row; the ones other keys have (n N new chat, R release, G go on, S stop) are not used */
const LAZY_LETTERS={H:'home',W:'plan',Y:'needs',V:'review',X:'concepts',O:'goals',T:'tools',',':'settings',A:'projects',c:'sessions'};
const lazyPanelOf=k=>LAZY_PANELS.find(x=>x[0]===k||x[1]===LAZY_LETTERS[k]);
const LAZY_ROW_KEYS=[['J K','move the Plans row down or up'],['e','edit the row'],['n','add a task (on Plans), else new chat'],['g','the row\'s changes'],
  ['D','delete the chat or row (with Undo)'],['r','rename the chat'],['o','open the row'],['a','approve, or answer the Needs you row'],['R','release when the running tasks land']];
const LAZY_KEYS=[['c 9','open the chats; again folds them'],...Object.entries(LAZY_LETTERS).filter(([,v])=>v!=='sessions').map(([l,v])=>{const p=LAZY_PANELS.find(x=>x[1]===v);return [`${l} ${p[0]}`,p[2]]}),['j k','move, or scroll the main pane'],['Enter l','open in the main pane'],['h l','previous or next tab; h on the first goes back'],
  ['i','type in the box (insert mode)'],['Esc','back to normal mode'],['a d p','approve, drop or park the row'],['n N','new chat (n on Plans adds a task)'],['?','this list of keys']];
const LAZY_INSERT_KEYS=[['Esc','normal mode'],['Enter','send'],['↑ ↓','earlier messages'],['Ctrl+C','interrupt the chat']];
const UI_THEMES=[['','Standard'],['ryha','ryha'],['light','light'],['terminal','terminal'],['omarchy','omarchy']];
function uiLook(){
  const d={theme:'',layout:'standard',keybar:true};
  /* B911: a saved look from an older page or another browser (a theme no longer in UI_THEMES, a non-object, a bad
     layout) falls back to the defaults, so the Look and layout sheet always draws */
  let u;try{u=JSON.parse(store.get(UI_KEY)||'{}')}catch(e){u=null}
  if(!u||typeof u!=='object'||Array.isArray(u))return d;
  if(UI_THEMES.some(([n])=>n===u.theme))d.theme=u.theme;
  if(u.layout==='lazy')d.layout='lazy';
  if(typeof u.keybar==='boolean')d.keybar=u.keybar;
  return d;
}
function uiSet(k,v){const u=uiLook();u[k]=v;store.set(UI_KEY,JSON.stringify(u));uiApply();render(true)}
/* the look on the page's root: data-ui picks theme.py's colours (web.ui_themes_css), data-theme their light or dark */
function uiApply(){
  const r=document.documentElement, u=uiLook(), on=UI_THEMES.some(([n])=>n&&n===u.theme);
  if(on){r.dataset.ui=u.theme;r.dataset.theme=getComputedStyle(r).colorScheme==='light'?'light':'dark'}
  else{delete r.dataset.ui;delete r.dataset.theme}
  r.classList.toggle('lazy',u.layout==='lazy');r.classList.toggle('lazybar',u.layout==='lazy'&&!!u.keybar);
  keyBarDraw();lazySideRedraw();
}
/* F814: the sidebar's Lazyrunner order (folded Chats, LAZY_NAV) depends on the layout and the width: redraw it when that flips */
let LZSIDE=null;
function lazySideRedraw(){const w=lazySide();if(w===LZSIDE)return;LZSIDE=w;if(S.snap)side()}
addEventListener('resize',lazySideRedraw);
/* B971: the keys work at every width; narrower than 760px the sidebar is the drawer (lazyNarrow): its rows are moved in
   only while it is open, 2 opens it, and a panel key or Esc closes it */
const lazyOn=()=>document.documentElement.classList.contains('lazy');
const lazyNarrow=()=>$('app').clientWidth<760;
/* FIX3: page mode: Enter on the Tools or Settings panel goes into its page; there the keys move between its controls.
   A text field or select the highlight lands on is typed in only after i or Enter (LZ.typing) */
const LAZY_PAGES=['tools','settings'], LZ={page:'',typing:false};
const LAZY_PAGE_KEYS=[['j k Tab','next or previous control'],['h l','previous or next tab'],['Enter Space','press the control'],
  ['i Enter','type in the field'],['Esc','leave the page']];
const LAZY_TYPING_KEYS=[['Esc','stop typing']];
const lazyInsert=()=>typingIn(document.activeElement)&&(!LZ.page||LZ.typing||!!S.sheet);
const lazyCtls=()=>[...$('body').querySelectorAll('button,input,select,textarea,a[href],[contenteditable],[tabindex]:not([tabindex="-1"])')]
  .filter(b=>b.offsetParent&&!b.disabled);
function lazyCtlMove(d){
  const cs=lazyCtls();if(!cs.length)return;
  const i=cs.indexOf(document.activeElement), n=cs[i<0?(d>0?0:cs.length-1):(i+d+cs.length)%cs.length];
  n.focus();n.scrollIntoView({block:'nearest'});keyBarDraw();
}
function lazyPageEnter(v){LZ.page=v;LZ.typing=false;requestAnimationFrame(()=>lazyCtlMove(1));keyBarDraw()}
function lazyPageLeave(){
  const v=LZ.page;LZ.page='';LZ.typing=false;
  const r=$('sidein').querySelector(`[data-view="${v}"]`);if(r)r.focus();keyBarDraw();
}
/* B1340: a shortcut letter as the person meant it: Caps Lock never changes a shortcut (its letter's case is flipped
   back), and a letter with only one binding answers to both cases (Shift+j is j); only a letter with its own Shift
   shortcut (n and N, j and J) keeps Shift's meaning. bound(k): is k a key here */
const LAZY_GO_KEYS='jkilhN?adpDJKengroR';
function lazyKeyOf(key,caps,bound){
  if(typeof key!=='string'||!/^[a-zA-Z]$/.test(key))return key;
  let k=key;
  if(caps)k=k===k.toLowerCase()?k.toUpperCase():k.toLowerCase();
  if(bound(k))return k;
  const o=k===k.toLowerCase()?k.toUpperCase():k.toLowerCase();
  return bound(o)?o:k;
}
const lazyBound=k=>LAZY_GO_KEYS.includes(k)||!!lazyPanelOf(k)||LAZY_RUN_KEYS.includes(k);
const lazyCaps=e=>!!(e.getModifierState&&e.getModifierState('CapsLock'));
const lazyKey=(e,bound=lazyBound)=>lazyKeyOf(e.key,lazyCaps(e),bound);
/* the keys inside a page; true when the key was one of them */
function lazyPageKey(e){
  const k=lazyKey(e,x=>'jkhli'.includes(x)||!!lazyPanelOf(x)), at=document.activeElement, field=typingIn(at);
  if(LZ.typing){if(k!=='Escape')return false;LZ.typing=false;keyBarDraw();return true}
  const go={j:()=>lazyCtlMove(1),k:()=>lazyCtlMove(-1),Tab:()=>lazyCtlMove(e.shiftKey?-1:1),
    h:()=>lazyTab(-1),l:()=>lazyTab(1),Escape:lazyPageLeave,
    i:()=>{if(field){LZ.typing=true;keyBarDraw()}},
    Enter:()=>{if(field){LZ.typing=true;keyBarDraw()}else if(at&&at!==document.body)at.click()},
    ' ':()=>{if(at&&at!==document.body&&!field)at.click()}}[k];
  if(lazyPanelOf(k)){LZ.page='';lazyPanel(k);keyBarDraw();return true}  // a panel key goes straight to another panel
  if(!go)return field;  // other keys never type in a field that is only highlighted
  go();return true;
}
const lazyRunKeys=()=>LAZY_RUN_KEYS.map(k=>controlsOf('run').find(c=>c.tui===k)).filter(Boolean).map(c=>[c.tui,c.label]);
SHEETS.lazykeys=()=>`<h2>Keys</h2>${(atAll()?LAZY_ALL_KEYS:LAZY_KEYS).concat(lazyOnWork()?lazyRunKeys():[],LAZY_ROW_KEYS.filter(([k])=>k!=='R'||lazyOnWork())).map(([k,w])=>`<div class="it setrow"><span class="grow">${esc(w)}</span><span class="k">${esc(k)}</span></div>`).join('')}<div class="btns"><button class="btn" data-closesheet>Done</button></div>`;
document.addEventListener('change',e=>{const t=e.target, k=t.dataset&&t.dataset.uiset;if(k)uiSet(k,t.type==='checkbox'?t.checked:t.value)});
/* what j and k move between: the panels' rows in the sidebar (B971: a closed drawer's rows are left out) */
const lazyRows=()=>(atAll()?lazyAllRows():[...$('sidein').querySelectorAll('button[data-view],[data-chatsfold],[data-thread],[data-new]')]).filter(b=>b.offsetParent&&!(lazyNarrow()&&!S.drawer&&$('side').contains(b)));
/* FIX4: on All projects (Overview and Devices) j/k walk the sidebar's Overview, projects and Devices rows, then the
   Overview's project cards; Enter or l opens the focused project, h goes back to the project */
const lazyAllRows=()=>[...$('sidein').querySelectorAll('[data-alltab],a.prow[data-pkey]'),...$('body').querySelectorAll('.pname[data-pkey]')];
const LAZY_ALL_KEYS=[['j k','next or previous project'],['Enter l','open the project'],['h','back to the project'],['H W 2 …','a view or the chats of the project'],['?','this list of keys']];
function lazyAllKey(k){
  const at=document.activeElement, rs=lazyRows(), on=rs.includes(at);
  if(k==='j'||k==='k'){if(!on){const f=rs.find(r=>r.classList.contains('on'))||rs[0];if(f){f.focus();f.scrollIntoView({block:'nearest'})}return true}
    lazyMove(k==='j'?1:-1);return true}
  if(k==='Enter'||k==='l'){if(on)at.click();return true}
  if(k==='h'){goDown(false,true);return true}
  return false;
}
function lazyPanel(k){
  const p=lazyPanelOf(k);if(!p)return;
  /* B913: All projects (the Overview and Devices) goes up a level, the way the sidebar's All projects row does */
  if(p[1]==='projects'){if(atAll())focusSide('[data-alltab]');else goUp(false,true);return}
  /* from All projects: back into the project first, as its rows are not in the sidebar there */
  if(atAll()){if(p[1]!=='sessions')S.below={v:p[1],t:null,c:null};goDown(false,true);if(atAll())return}
  if(p[1]==='sessions'&&lazySide()){lazyChats();return}
  const b=p[1]==='sessions'?$('sidein').querySelector('[data-thread]')||$('sidein').querySelector('[data-new]'):$('sidein').querySelector(`[data-view="${p[1]}"]`);
  if(!b)return;
  if(p[1]==='sessions'&&lazyNarrow()&&!S.drawer){S.drawer=true;render();let n=0;
    const f=()=>{const r=$('sidein').querySelector('[data-thread]')||$('sidein').querySelector('[data-new]');if(!r||!S.drawer)return;r.focus();
      if(document.activeElement!==r&&++n<20)setTimeout(f,30)};f();return}  // B971: the row takes the focus once the drawer shows
  b.focus();if(p[1]!=='sessions')b.click();
}
/* 2 on a wide window: unfolds Chats and goes to the open chat's row, or the first one; pressed again there, folds them */
function lazyChats(){
  const side=$('sidein'), at=document.activeElement, rows=()=>[...side.querySelectorAll('[data-thread]:not([data-k^="ag:"])')];
  if(chatsOpen()&&(rows().includes(at)||side.contains(at)&&at.matches('[data-chatsfold]'))){chatsFlip();return}
  if(!chatsOpen())chatsFlip();
  const rs=rows(), r=rs.find(b=>b.dataset.thread===S.thread)||rs[0]||side.querySelector('[data-chatsfold]');
  if(r){r.focus({preventScroll:true});r.scrollIntoView({block:'nearest'})}
}
function lazyMove(d){
  const rs=lazyRows(), i=rs.indexOf(document.activeElement);
  if(i<0){$('body').scrollBy({top:d*80});return}
  const n=rs[Math.max(0,Math.min(rs.length-1,i+d))];if(!n)return;n.focus();n.scrollIntoView({block:'nearest'});
  /* F484b: a chat row the highlight lands on shows that chat on the right; the highlight stays in the sidebar */
  const t=n.dataset.thread;if(!t||S.thread===t)return;
  n.click();lazyKeepRow(t);
}
/* FIX2: open() hands the focus to the chat's box 50ms later (182-send.js); a preview takes it back to the row, so
   j/k go on to the next chat; only Enter or l enter the chat */
function lazyKeepRow(t){
  const back=()=>{if(S.thread!==t)return;const r=$('sidein').querySelector(`[data-thread="${CSS.escape(t)}"]`);
    if(r&&document.activeElement!==r){r.focus({preventScroll:true});r.scrollIntoView({block:'nearest'})}};
  requestAnimationFrame(back);setTimeout(back,120);
}
/* a tab: a pressed button among its group's in the main pane (Settings' tabs, a view's filters) */
function lazyTab(d){
  const g=document.querySelector('.main [role="group"]:has([aria-pressed="true"])'), bs=g?[...g.querySelectorAll('[aria-pressed]')]:[], i=bs.findIndex(b=>b.getAttribute('aria-pressed')==='true');
  const n=bs[i+d];if(n){n.click();return true}
  if(d<0){const back=$('top').querySelector('[data-home]');if(back){back.click();return true}}
  return false;
}
function lazyRowAct(word){
  const at=document.activeElement, row=at&&at.closest&&at.closest('.card,.crow,.it');if(!row)return;
  const b=[...row.querySelectorAll('button')].find(x=>x.textContent.trim().toLowerCase().startsWith(word));if(b)b.click();
  return !!b;
}
/* F484a: press the page's own button for `sel`, one in view; none drawn here: open panel `panel` (Home holds the Run
   card, Plans the Add a task button) and press it there */
/* B914: n and N open a new chat like c; n on the Plans panel keeps 'add a task' */
const lazyOnPlans=()=>'plan'===S.view&&!S.thread;
function lazyNewChat(){const b=document.querySelector('[data-new]');if(b)b.click()}
function lazyPress(sel,panel){
  const on=()=>[...document.querySelectorAll(sel)].find(b=>b.offsetParent&&!b.disabled);
  let b=on();if(b){b.click();return}
  if(!panel)return;lazyPanel(panel);requestAnimationFrame(()=>{b=on();if(b)b.click()});
}
/* J/K: the focused Plans row's grip moves it, as its arrow keys do */
function lazyGrip(d){
  const at=document.activeElement, row=at&&at.closest&&at.closest('.card,.crow,.it'), g=at&&at.closest&&at.closest('[data-grip]')||row&&row.querySelector('[data-grip]');
  if(g)gripStep(g.dataset.grip,d);
}
/* r: rename the focused chat (the sidebar row) or the shown one */
/* F599: D deletes the focused row the way its own Delete does (a chat: the same Undo the row's Delete gives; a Plans row:
   its menu's Remove, with Undo); a row with no delete says so */
function lazyDelete(){
  const at=document.activeElement, row=at&&at.closest&&at.closest('.card,.crow,.it');
  const t=at&&at.dataset&&at.dataset.thread;
  const b=t?document.querySelector(`[data-del="${CSS.escape(t)}"]`):row&&row.querySelector('[data-del],[data-menuact="menu_remove"]');
  if(b){b.click();return true}
  const m=row&&row.querySelector('[data-planmenu]'), id=m&&m.dataset.planmenu, q=id&&(PM.rows||[]).find(x=>menuId(x)===id);
  if(q&&(q.menu||[]).includes('menu_remove')){menuAct('menu_remove',id);return true}
  toast('D: nothing to delete here');return false;
}
function lazyRename(){
  const at=document.activeElement, t=at&&at.dataset&&at.dataset.thread||S.thread;
  if(t&&sessionOf(t))startRename(t);
}
function lazyAnswer(){
  if(lazyRowAct('approve'))return;
  const at=document.activeElement, row=at&&at.closest&&at.closest('.card.need');if(!row)return;
  const b=[...row.querySelectorAll('[data-ctl]')].find(x=>isAnswer(x.dataset.ctl))||row.querySelector('.tap,[tabindex]');if(b)b.click();
}
document.addEventListener('keydown',e=>{
  if(!lazyOn()||e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return;
  if(LZ.page&&(S.view!==LZ.page||S.thread)){LZ.page='';LZ.typing=false;keyBarDraw()}  // the page was left another way
  if(LZ.page&&!S.sheet){if(lazyPageKey(e)){e.preventDefault();e.stopPropagation()}return}
  if(lazyInsert())return;
  if(S.sheet&&e.key!=='?')return;  // a sheet has its own keys (Esc closes it)
  const k=lazyKey(e), inSide=$('side').contains(document.activeElement);
  if(atAll()&&lazyAllKey(k)){e.preventDefault();return}
  /* FIX3: Enter on the Tools or Settings panel goes into its page */
  const pv=inSide&&document.activeElement.dataset.view;
  if(k==='Enter'&&LAZY_PAGES.includes(pv)){e.preventDefault();if(S.view!==pv||S.thread)document.activeElement.click();lazyPageEnter(pv);return}
  const go={j:()=>lazyMove(1),k:()=>lazyMove(-1),i:()=>{const b=document.querySelector('[data-in]');if(b){b.focus();keyBarDraw()}},
    l:()=>{if(inSide)document.activeElement.click();else lazyTab(1)},h:()=>{if(!lazyTab(-1)){const r=lazyRows().find(b=>b.classList.contains('on'));if(r)r.focus()}},
    N:lazyNewChat,'?':()=>S.sheet==='lazykeys'?closeSheet():openSheet('lazykeys'),
    a:lazyAnswer,d:()=>lazyRowAct('drop'),p:()=>lazyRowAct('park'),D:lazyDelete,
    J:()=>lazyGrip(1),K:()=>lazyGrip(-1),e:()=>lazyRowAct('edit'),n:()=>lazyOnPlans()?lazyPress('[data-about="new"]','2'):lazyNewChat(),
    g:()=>lazyRowAct('changes')||lazyRowAct('diff'),r:lazyRename,o:()=>{const a=document.activeElement;if(a&&a!==document.body)a.click()},
    R:()=>!lazyOnWork()?toast('R: on the Work page'):((S.snap&&S.snap.release_acts)||[]).includes('release_wait')?lazyCtl('release_wait'):toast('R: no release to start now',true)}[k]
    ||(lazyPanelOf(k)?()=>lazyPanel(k):LAZY_RUN_KEYS.includes(k)?()=>lazyRunKey(k):null);
  if(!go)return;
  e.preventDefault();go();
});
document.addEventListener('focusin',()=>{if(LZ.typing&&!typingIn(document.activeElement))LZ.typing=false});
/* B894: in lazyrunner the chat box takes the focus only when the person asks (i, a click or tap, Tab): open() focuses it
   on every chat switch (182-send.js), which flashed INSERT on the key bar; that focus is handed back */
LZ.want=false;
document.addEventListener('pointerdown',e=>{if(e.target.closest&&e.target.closest('[data-in]'))LZ.want=true},true);
document.addEventListener('keydown',e=>{if(e.key==='Tab'||(lazyKey(e)==='i'&&!lazyInsert()))LZ.want=true},true);
document.addEventListener('focusin',e=>{const t=e.target;
  if(!lazyOn()||!t.matches||!t.matches('[data-in]')){LZ.want=false;return}
  if(LZ.want){LZ.want=false;return}
  if(LZ.inBox)return;
  if(Date.now()<LZ.wantUntil)return;
  t.blur();keyBarDraw();
},true);
/* B910: while the person types in the chat box, a redraw (a decision's buttons drawn in the chat) keeps insert mode:
   the box drawn again takes the focus back, and a focus lost to nothing (the old box removed) returns to the box */
LZ.inBox=false;
/* B912: a script's focus elsewhere (a decision popup, a sheet or card that focuses its button, a redraw) while the person
   types is given back to the box: only the person leaves insert mode (Esc, Tab, a click or tap elsewhere) */
document.addEventListener('focusin',e=>{const t=e.target, box=!!(t.matches&&t.matches('[data-in]'));
  if(LZ.inBox&&!box&&lazyOn()&&document.querySelector('[data-in]')){
    setTimeout(()=>{const b=LZ.inBox&&document.querySelector('[data-in]');if(b&&document.activeElement!==b){b.focus({preventScroll:true});keyBarDraw()}},0);return}
  LZ.inBox=!!(lazyOn()&&box&&(LZ.inBox||document.activeElement===t))});
document.addEventListener('keydown',e=>{if(e.key==='Escape'||e.key==='Tab')LZ.inBox=false},true);
document.addEventListener('pointerdown',e=>{if(!(e.target.closest&&e.target.closest('[data-in]')))LZ.inBox=false},true);
document.addEventListener('focusout',e=>{if(!LZ.inBox||e.relatedTarget||!e.target.matches||!e.target.matches('[data-in]'))return;
  setTimeout(()=>{if(!LZ.inBox)return;const a=document.activeElement;if(a&&a!==document.body)return;
    const b=document.querySelector('[data-in]');if(b){b.focus({preventScroll:true});keyBarDraw()}},0)});
/* B909: the + chat button (or c) opens the new chat in insert mode, and an image pasted in the chat box keeps insert
   mode: for a moment the box may take the focus open() or the redraw gives it, and a pasted image gives it back */
LZ.wantUntil=0;
const lazyWantBox=()=>{LZ.wantUntil=Date.now()+1500};
document.addEventListener('pointerdown',e=>{if(e.target.closest&&e.target.closest('[data-new]'))lazyWantBox()},true);
document.addEventListener('keydown',e=>{if((lazyKey(e)==='N'||(lazyKey(e)==='n'&&!lazyOnPlans()))&&lazyOn()&&!lazyInsert()&&!S.sheet&&!LZ.page)lazyWantBox()},true);
document.addEventListener('paste',e=>{
  if(!lazyOn()||!e.target.matches||!e.target.matches('[data-in]')||!(e.clipboardData?.files||[]).length)return;
  lazyWantBox();
  const back=()=>{const b=document.querySelector('[data-in]');if(b&&document.activeElement!==b){b.focus({preventScroll:true});keyBarDraw()}};
  for(const ms of [0,100,400])setTimeout(back,ms);
},true);
for(const t of ['focusin','focusout'])document.addEventListener(t,()=>setTimeout(keyBarDraw));
/* BUG6: the first uiApply() is at the end of 189-lazyrun.js: here LAZY_BAR (189-lazybar.js, after this file) is not set yet */
/* FIX7: a UI theme reaches every session terminal (a chat's, a slot's, Tools'): its xterm colours come from the page's
   CSS variables, set again live on each theme change and after each arLook (which would put the frame's own look back).
   Standard (no data-ui) leaves the frame's own look */
function uiTermTheme(){
  const r=document.documentElement;if(!r.dataset.ui)return null;
  const cs=getComputedStyle(r), v=k=>cs.getPropertyValue('--'+k).trim();if(!v('bg'))return null;
  const t={background:v('bg'),foreground:v('fg'),cursor:v('fg'),cursorAccent:v('bg'),selectionBackground:v('bubble'),
    black:v('bubble'),red:v('bad'),green:v('ok'),yellow:v('warn'),blue:v('kblue'),magenta:v('kpurple'),cyan:v('kteal'),white:v('fg'),
    brightBlack:v('muted'),brightRed:v('accent2'),brightGreen:v('ok'),brightYellow:v('warn'),brightBlue:v('kindigo'),
    brightMagenta:v('kpurple'),brightCyan:v('kteal'),brightWhite:v('fg')};
  for(const k in t)if(!t[k])delete t[k];
  return t;
}
function uiTermPaint(w){
  try{
    if(!w||!w.arLook)return;
    if(!w._arThemed){const own=w.arLook;w._arThemed=true;w.arLook=function(to){own.call(w,to);uiTermPaint(w)};return}
    const t=uiTermTheme();if(!t||!w.term)return;
    w.document.documentElement.style.setProperty('--ar-bg',t.background);w.term.options.theme=t;
  }catch(e){}
}
function uiTermsAgain(){
  for(const f of document.querySelectorAll('iframe'))try{const w=f.contentWindow;if(!w||!w.arLook)continue;
    if(!w._arThemed)uiTermPaint(w);w.arLook()}catch(e){}
}
setInterval(()=>{for(const f of document.querySelectorAll('iframe'))try{const w=f.contentWindow;if(w&&w.arLook&&!w._arThemed){uiTermPaint(w);w.arLook()}}catch(e){}},300);
if(window.MutationObserver)new MutationObserver(uiTermsAgain).observe(document.documentElement,{attributes:true,attributeFilter:['data-ui']});
