/* --- F669 (concept K41, option C): the phone's tab bar ----------------------------------------------------------
   Under the page on a narrow screen: Needs you (with its count), Tasks (Running now, Up next and Done), the round mic
   for Talk in the middle, Chats (the chat switcher) and Goals. Devices and Settings stay in the ☰ menu's foot. A wide
   screen keeps the sidebar alone (CSS hides the bar). Not drawn in a chat, on Talk or on Runner Home's own page. */
const TASK_VIEWS=['status','plan','history'];
I.chat=I.chat||ic('<path d="M4 5h16v11H9l-5 4z"/>');  // a speech bubble
const tabOn=k=>k==='plan'?TASK_VIEWS.includes(S.view):S.view===k;
function tabHTML(){
  const n=needsCount();
  return TABS.map(([k,l])=>k==='talk'
    ?`<button type="button" class="tab tabmic" data-view="talk" aria-label="Talk" title="Talk">${I.talk}</button>`
    :`<button type="button" class="tab${tabOn(k)?' on':''}" ${k==='chats'?'data-chats aria-haspopup="dialog"':`data-view="${k}"`}${tabOn(k)?' aria-current="page"':''}>${I[k==='chats'?'chat':k]||''}<span>${l}</span>${k==='needs'&&n?`<span class="n" data-k="n:tab" data-roll data-v="${n}">${n}</span>`:''}</button>`).join('');
}
function tabDraw(){
  const el=$('tabbar');if(!el)return;
  const off=HOME_PAGE||atAll()||!!S.thread||S.view==='talk';
  el.hidden=off;if(!off)setHTML(el,tabHTML());
}
/* F686: the number keys 1 to 7 open the sidebar's entries in its order (navKey); Lazyrunner has its own (lazyPanel); not while typing,
   with a sheet open, with a modifier held, or on Runner Home's own page */
addEventListener('keydown',e=>{  // the window's: tests find 184-keys.js's document listener by its text
  const m=/^(?:Digit|Numpad)([1-9])$/.exec(e.code||'');
  if(!m||lazyOn()||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||HOME_PAGE||S.sheet||typingIn(e.target))return;
  const k=navKey(m[1]);if(!k)return;
  e.preventDefault();goView(k);
});
