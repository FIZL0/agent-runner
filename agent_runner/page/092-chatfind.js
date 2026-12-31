/* F873: the Chats search, over every chat of the project, ended ones too. The server finds (chat_search.py), as the Plan
   view's search does (F212). Functions only, its state in S.cfind: key: the words asked, at: the ask's number, got: the last answer */
function chatFindState(){return S.cfind=S.cfind||{key:'',at:0,wait:0,got:null,err:''}}
function chatFindWant(){return String(S.f.chatq||'').trim()}
function chatFindField(){return `<div class="chatq"><span class="setq grow"><input class="fld" type="search" data-f="chatq" placeholder="Find a chat" aria-label="Find a chat"><button type="button" class="x" data-chatqclear aria-label="Clear search"${S.f.chatq?'':' hidden'}>${I.x}</button></span></div>`}
/* asked again when the words change; an answer to an older ask is dropped */
function chatFindAsk(){
  const c=chatFindState(), q=chatFindWant();
  if(q===c.key)return;
  clearTimeout(c.wait);c.key=q;c.at++;c.err='';
  if(q)c.wait=setTimeout(chatFindLoad,200);else c.got=null;
}
async function chatFindLoad(){
  const c=chatFindState(), q=chatFindWant(), at=++c.at;let j;
  try{j=await (await fetch(tq('chat-search?q='+encodeURIComponent(q)))).json()}catch(e){j={ok:false,out:'Could not reach the run page.'}}
  if(at!==c.at)return;
  if(j&&j.ok){c.got=j;c.err='';clearTimeout(c.poll);if(j.deep&&j.deep.state==='running')c.poll=setTimeout(()=>{if(chatFindWant()===q)chatFindLoad()},4000)}else c.err=plainOut(j||{},'The chats could not be searched.');
  render(true);
}
/* a hit: its title, when it last spoke, one line around the match, and whether it is closed; a tap opens it (an ended one resumes) */
function chatFindRow(h){
  const when=h.at?agoWords(h.at*1000,' ago'):'', on=S.thread===h.name?'on':'';
  return `<button class="thread chathit ${on}" data-thread="${esc(h.name)}"${h.id?` data-hitid="${esc(h.id)}"`:''} data-k="find:${esc(h.name)}">${h.closed?'<span class="off" title="not running"></span>':''}<span class="t"><span class="tt">${esc(h.title)}</span><span class="small">${esc([when,h.closed?'closed':''].filter(Boolean).join(' · '))}</span>${h.line?`<span class="small hitline">${esc(h.line)}</span>`:''}</span></button>`;
}
function chatFindRows(){
  chatFindAsk();
  const c=chatFindState(), q=chatFindWant(), g=c.got;
  if(c.err)return `<div class="none">${esc(c.err)}</div>`;
  if(!g||g.q!==q)return '<div class="none">Loading…</div>';
  if(!g.hits.length)return '<div class="none">No chat matches.</div>'+chatDeepRows(g,true);
  return g.hits.map(chatFindRow).join('')+(g.more?`<div class="none">${g.more} more. Add a word to find fewer.</div>`:'')+chatDeepRows(g,false);
}
/* F878: a hit on a message opens the chat at that message: the tap leaves where to go in HX.goto (read in pastSeek),
   before the click's own handler opens the chat */
function chatFindTap(e){const b=e.target.closest&&e.target.closest('.chathit[data-hitid]');if(b)HX.goto={n:b.dataset.thread,id:b.dataset.hitid}}
if(document.addEventListener)document.addEventListener('click',chatFindTap,true);  // a test's stand-in document may have none
/* F874: Search deeper, for a chat whose words are not remembered: one control session looks by meaning
   (chat_search_deep.py) and its picks come back in the search's answer ('deep') as buttons that open each chat.
   Always below the hits; the main action (a full button) when there are none. */
function chatDeepRows(g,main){
  const d=g.deep||{}, c=chatFindState(), asked=c.deepQ===g.q;
  if(d.state==='done'){
    const picks=(d.picks||[]).map(p=>`<button class="thread chathit chatpick" data-thread="${esc(p.name)}" data-k="deep:${esc(p.name)}"><span class="t"><span class="tt">${esc(p.title)}</span><span class="small">${esc(p.at?new Date(p.at*1000).toLocaleDateString(undefined,{day:'numeric',month:'short',year:'numeric'}):'')}</span>${p.why?`<span class="small hitline">${esc(p.why)}</span>`:''}</span></button>`).join('');
    const ask=d.question?`<div class="none">${esc(d.question)}</div>${d.name?`<button class="btn" data-thread="${esc(d.name)}">Answer in the search chat</button>`:''}`:'';
    return `<div class="shead">Found by a deeper search</div>${picks||'<div class="none">No chat fits well.</div>'}${ask}`;
  }
  if(d.state==='running'||asked)return `<div class="none">Searching deeper…</div>${d.name?`<div class="chatdeep"><button class="btn" data-thread="${esc(d.name)}">Watch the search</button></div>`:''}`;
  return `<div class="chatdeep"><button type="button" class="btn${main?' acc':''}" data-chatdeep>Search deeper</button></div>`;
}
/* the tap: one session per words; a second tap while it is asked or running starts none */
function chatDeepTap(e){
  const b=e.target.closest&&e.target.closest('[data-chatdeep]');if(!b)return;
  e.preventDefault();e.stopPropagation();
  const c=chatFindState(), q=chatFindWant(), d=(c.got&&c.got.q===q&&c.got.deep)||{};
  if(!q||c.deepQ===q||d.state==='running')return;
  c.deepQ=q;outbox('chat_search_deep',{words:q},{say:'Search deeper: '+q});
  setTimeout(()=>{if(chatFindWant()===q)chatFindLoad()},1500);render(true);
}
if(document.addEventListener)document.addEventListener('click',chatDeepTap,true);
