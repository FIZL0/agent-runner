/* --- F466d: the Tools page's terminal: a shell on this machine, over https or loopback only. What is typed and shown
   stays in this tab (S.terms) and the run's memory; nothing keeps it. Its output is drawn straight into the sheet's
   parts, so the sheet's markup never changes while it runs.
   F679 (concept K42, option C): the terminal fills the screen, with tabs (Project, Home, a task's worktree, +), a key
   bar whose Ctrl and Alt stay down for the next key, a sideways swipe that moves the cursor, and the Nerd Font (tools_terminal.NERD_FONT)
   when the device has it. Each tab's frame or box is made once and kept, so a tab switch never restarts a shell. */
const TERM_KEYS=[['Esc','\x1b'],['Tab','\t'],['↑','\x1b[A'],['↓','\x1b[B'],['←','\x1b[D'],['→','\x1b[C'],['^C','\x03'],['^D','\x04'],['|','|'],['~','~'],['/','/'],['-','-']];
function terminalHTML(){
  const d=S.tools||{}, off=d.secure?'':'disabled', n=d.terminals||0;
  return card(`${toolRow(toolHead('page:terminal','<b>Terminal</b>',n?`${n} open`:'A shell in the project'),`<button class="btn" data-tool="termopen" data-where="project" aria-label="Open a terminal in the project" ${off}>Open</button>`)}${toolOpen('page:terminal')?`<div class="foldin toolin" data-k="fold:tool:page:terminal"><div class="small">It runs as the runner's user. Agents cannot open or read it, and nothing typed is kept. It ends when you close it, close the tab, or after 15 min with nothing typed.</div>
    <div class="btns tight"><button class="btn" data-tool="termopen" data-where="home" ${off}>Open in home</button>${n?`<button class="btn bad" data-tool="termendall">End every terminal (${n})</button>`:''}</div></div>`:''}`,'','data-k="terminal"');
}
/* the sheet's markup is fixed: tabs, frames and words are put in by termDraw() */
SHEETS.terminal=()=>`<div class="termsheet"><div class="termbar"><div class="termtabs" id="termtabs" role="tablist" aria-label="Terminals"></div><button class="btn termadd" data-tool="termplaces" aria-label="New terminal">+</button><button class="btn bad" id="termstop" data-tool="termstop" aria-label="Stop the command" hidden>Stop</button><button class="btn" data-tool="termclose" aria-label="End this terminal">End</button><button class="btn" data-tool="termhide" aria-label="Close the terminal">✕</button></div>
  <div class="btns termplaces" id="termplaces" hidden></div>
  <div class="termbody" id="termbody"></div>
  <div class="termkeys" role="group" aria-label="Keys"><button class="btn termmod" data-tool="termmod" data-m="ctrl" aria-pressed="false">Ctrl</button><button class="btn termmod" data-tool="termmod" data-m="alt" aria-pressed="false">Alt</button>${TERM_KEYS.map(([l],i)=>`<button class="btn" data-tool="termkey" data-i="${i}">${esc(l)}</button>`).join('')}<button class="btn" data-tool="termcopy">Copy</button><button class="btn" data-tool="termpaste">Paste</button></div>
  <div class="termline" id="termline" hidden><input class="fld" id="termin" aria-label="Command" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="send"><button class="btn pri" data-tool="termenter">Send</button></div>
  <div class="small" id="terminstall" hidden></div>
  <div class="small" id="termsaid" role="status"></div></div>`;
function termAll(){return S.terms||(S.terms={tabs:[],on:-1,mod:''})}
function termOn(){const a=termAll();return a.tabs[a.on]||null}
/* the tab bar, and which tab's frame or box shows */
function termDraw(){
  const a=termAll(), bar=$('termtabs'), body=$('termbody');if(!bar||!body)return;
  bar.innerHTML=a.tabs.map((t,i)=>`<button class="btn termtab${i===a.on?' on':''}" role="tab" aria-selected="${i===a.on}" data-tool="termtab" data-i="${i}">${esc(t.label)}</button>`).join('');
  for(const t of a.tabs)if(!t.el||!t.el.isConnected){
    if(t.frame){t.el=document.createElement('iframe');t.el.className='termframe';t.el.title='Terminal: '+t.label;t.el.allow='clipboard-read; clipboard-write';t.el.src=`t/${encodeURIComponent(T)}/${t.frame}/`;t.el.addEventListener('load',()=>termHook(t))}
    else{t.el=document.createElement('pre');t.el.className='out termout';t.el.setAttribute('role','log');t.el.setAttribute('aria-live','off');t.el.textContent=t.text;termSwipe(t.el,t)}
    body.appendChild(t.el)}
  a.tabs.forEach((t,i)=>{t.el.hidden=i!==a.on});
  const t=termOn();
  $('termline').hidden=!t||!!t.frame;$('termstop').hidden=!(t&&t.cmd);
  const ins=$('terminstall');ins.hidden=!(t&&t.install);if(t&&t.install)ins.innerHTML=`For a full terminal (colours, vim, htop), install ttyd: <code>${esc(t.install)}</code>`;
  termModDraw();
}
function termModDraw(){const m=termAll().mod;for(const b of document.querySelectorAll('.termmod')){const on=b.dataset.m===m;b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on))}}
/* Ctrl or Alt, when held down on the key bar, on the next key; then it lets go */
function termMod(d){
  const m=termAll().mod;if(!m)return d;termAll().mod='';termModDraw();
  if(m==='alt')return '\x1b'+d;
  if(d.length!==1)return d;
  const c=d.toUpperCase(), k=c.charCodeAt(0);
  if(c===' '||c==='@')return '\x00';if(c==='?')return '\x7f';
  return k>=64&&k<=95?String.fromCharCode(k-64):d;
}
/* the xterm in a tab's frame, or null */
function termX(t){t=t||termOn();const f=t&&t.frame&&t.el;try{return f&&f.contentWindow&&f.contentWindow.term||null}catch(e){return null}}
function termType(d,t){const x=termX(t);if(!x){termSaid('The terminal is not ready yet.');return}
  if(x.input)x.input(d,true);else x._core.coreService.triggerDataEvent(d,true);x.focus()}
/* a frame's page: what is typed takes the held Ctrl or Alt; a sideways swipe moves the cursor */
function termHook(t){
  let doc;try{doc=t.el.contentDocument}catch(e){return}if(!doc)return;
  const take=(e,ch)=>{if(!termAll().mod||!ch||ch.length!==1)return;e.preventDefault();e.stopImmediatePropagation();termType(termMod(ch),t)};
  doc.addEventListener('keydown',e=>{if(!e.ctrlKey&&!e.altKey&&!e.metaKey)take(e,e.key)},true);
  doc.addEventListener('beforeinput',e=>{if(e.inputType==='insertText')take(e,e.data)},true);
  termSwipe(doc,t);
}
/* a touch that moves mostly sideways sends ← or → for every 12px; one that goes up or down stays a scroll */
function termSwipe(el,t){
  let x0=0,y0=0,way='',sent=0;
  el.addEventListener('touchstart',e=>{if(e.touches.length!==1){way='no';return}x0=e.touches[0].clientX;y0=e.touches[0].clientY;way='';sent=0},{passive:true});
  el.addEventListener('touchmove',e=>{if(way==='no'||e.touches.length!==1)return;const dx=e.touches[0].clientX-x0, dy=e.touches[0].clientY-y0;
    if(!way){if(Math.abs(dx)<10&&Math.abs(dy)<10)return;way=Math.abs(dx)>2*Math.abs(dy)?'side':'no';if(way==='no')return}
    const n=Math.trunc(dx/12);if(n===sent)return;const d=(n>sent?'\x1b[C':'\x1b[D').repeat(Math.abs(n-sent));sent=n;termSend(d,t)},{passive:true});
}
/* what a dumb terminal draws: colour codes out, backspace and a lone carriage return applied */
function termPlain(t){
  t=t.replace(/\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07|\x1b[()][A-Z0-9]/g,'').replace(/\r\n/g,'\n');
  let o='';for(const ch of t){if(ch==='\b')o=o.slice(0,-1);else if(ch==='\r')o=o.slice(0,o.lastIndexOf('\n')+1);else if(ch>=' '||ch==='\n'||ch==='\t')o+=ch}
  return o;
}
async function termPost(body){
  try{const r=await fetch(tq('tools'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const j=await r.json();return typeof labRan==='function'&&labRan(j)?labToolRan(body):j}
  catch(e){return {ok:false,out:'Could not reach the run page.'}}
}
function termSaid(w){const el=$('termsaid');if(el)el.textContent=w||''}
async function termPoll(t){
  if(t.busy||t.gone)return;t.busy=true;
  const j=await termPost({op:'term_read',id:t.id,at:t.at});t.busy=false;
  if(t.gone)return;
  if(S.sheet!=='terminal')return termEndAll();  // closed some other way (Esc, Back)
  if(!j.ok){if(t===termOn())termSaid(t.label+': '+plainOut(j,'The terminal has ended.'));return termStop(t)}
  t.at=j.at;if(j.data){t.text=(t.text+termPlain(j.data)).slice(-100000);if(t.el&&!t.frame){t.el.textContent=t.text;t.el.scrollTop=t.el.scrollHeight}}
  if(j.ended){if(t===termOn())termSaid(t.label+': '+(j.out||'the shell has ended.'));termStop(t)}
}
function termStop(t){clearInterval(t.timer);t.timer=0;t.cmd='';const b=$('termstop');if(b&&t===termOn())b.hidden=true}
async function termSend(data,t){t=t||termOn();if(!t)return;if(t.frame)return termType(data,t);const j=await termPost({op:'term_send',id:t.id,data});if(!j.ok)termSaid(plainOut(j,'That did not reach the terminal.'));termPoll(t)}
/* end one tab's shell and take its tab away */
function termEnd(t){const a=termAll(), i=a.tabs.indexOf(t);if(i<0)return;t.gone=true;termStop(t);termPost({op:'term_close',id:t.id});if(t.el)t.el.remove();a.tabs.splice(i,1);a.on=Math.min(a.on,a.tabs.length-1)}
function termEndAll(){const a=termAll();for(const t of [...a.tabs])termEnd(t);a.mod=''}
addEventListener('pagehide',()=>{for(const t of termAll().tabs)if(navigator.sendBeacon)navigator.sendBeacon(tq('tools'),new Blob([JSON.stringify({op:'term_close',id:t.id})],{type:'application/json'}))});
addEventListener('keydown',e=>{if(e.target&&e.target.id==='termin'&&e.key==='Enter'){e.preventDefault();termClick({dataset:{tool:'termenter'}})}});
addEventListener('beforeinput',e=>{if(e.target&&e.target.id==='termin'&&termAll().mod&&e.inputType==='insertText'&&e.data&&e.data.length===1){e.preventDefault();termSend(termMod(e.data))}});
/* a new tab in `where` (project, home, task:ID) */
async function termOpen(where,label){
  const j=await termPost({op:'term_open',where});
  if(!j.ok){if(S.sheet==='terminal')termSaid(plainOut(j,'The terminal could not open.'));else toast(plainOut(j,'The terminal could not open.'));return}
  const a=termAll(), t={id:j.id,at:0,text:'',busy:false,frame:j.frame||'',install:j.install||'',where,label:label||(where==='project'?'Project':where==='home'?'Home':where.slice(5))};
  a.tabs.push(t);a.on=a.tabs.length-1;t.timer=setInterval(()=>termPoll(t),j.frame?5000:700);
  if(S.sheet!=='terminal'){openSheet('terminal');popFrom($('sheet'))}  // F711: grows from the button on a desk
  termDraw();termSaid(j.out);termPoll(t);return t;
}
/* Run beside a command's Copy: a terminal in the project types it, and the bar has Stop (Ctrl+C) for it. A command of
   a Needs you item goes back to that item when its terminal closes (back). Runner Home has no terminal, so no Run */
const runBtn=cmd=>HOME_PAGE?'':`<button class="btn" data-tool="termrun" data-cmd="${esc(cmd)}" ${S.tools&&!S.tools.secure?'disabled title="Runs over https or on this machine only"':''}>Run</button>`;
/* a step's command may be for another machine: Run only where it is for this one */
const hostOf=h=>String(h||'').split('.')[0].toLowerCase();
const stepRun=m=>!m.on||hostOf(m.on)===hostOf((S.snap||{}).machine)?runBtn(m.cmd):'';
async function termRun(cmd){
  const back=S.sheet==='need'?S.sheetArg:'';
  if(S.sheet!=='terminal')termEndAll();
  const t=await termOpen('project','Run');if(!t)return;
  termAll().back=back;t.cmd=cmd;t.wait=!!t.frame;termDraw();
  if(!t.frame)return termSend(cmd+'\n',t);
  for(let i=0;i<100;i++){  // ttyd's shell is ready once it has drawn its prompt
    const x=termX(t), b=x&&x.buffer&&x.buffer.active;
    if(b&&(b.cursorX||b.cursorY)){t.wait=false;termType(cmd.replace(/\r?\n/g,'\r')+'\r',t);return}
    await new Promise(ok=>setTimeout(ok,100));
    if(t.gone||!t.wait)return;  // closed or stopped before it began
  }
  t.wait=false;t.cmd='';termDraw();if(t===termOn())termSaid('The terminal did not get ready, so nothing was run.');
}
async function termStopRun(){
  const t=termOn();if(!t||!t.cmd)return;
  if(t.wait){t.wait=false;t.cmd='';termDraw();termSaid('Stopped before it ran.');return}
  await termSend('\x03',t);termSaid('Stop sent. If it keeps going, press End.');
}
/* close the terminal's sheet: back to the Needs you item whose command ran, when there is one */
function termLeave(){const a=termAll(), id=a.back;a.back='';if(id&&needOf(id))openSheet('need',id);else closeSheet();return loadTools()}
async function termClick(x){
  const {tool,where}=x.dataset, a=termAll();
  if(tool==='termopen'){if(S.sheet!=='terminal'){termEndAll();a.back=''}return termOpen(where)}
  if(tool==='termrun')return termRun(x.dataset.cmd);
  if(tool==='termstop')return termStopRun();
  if(tool==='termplaces'){const el=$('termplaces');if(!el)return;if(!el.hidden){el.hidden=true;return}
    const j=await termPost({op:'term_places'});if(!j.ok){termSaid(plainOut(j,'That failed.'));return}
    el.innerHTML=j.places.map(p=>`<button class="btn" data-tool="termnew" data-where="${esc(p.where)}" data-label="${esc(p.label)}">${esc(p.label)}</button>`).join('');el.hidden=false;return}
  if(tool==='termnew'){$('termplaces').hidden=true;return termOpen(where,x.dataset.label)}
  if(tool==='termtab'){a.on=+x.dataset.i;termDraw();const X=termX();if(X)X.focus();return}
  if(tool==='termendall'){termEndAll();const j=await termPost({op:'term_close_all'});toast(plainOut(j,'That failed.'));return loadTools()}
  if(tool==='termclose'){const t=termOn();if(t)termEnd(t);if(a.tabs.length){termDraw();return}return termLeave()}
  if(tool==='termhide'){termEndAll();return termLeave()}
  if(tool==='termmod'){a.mod=a.mod===x.dataset.m?'':x.dataset.m;termModDraw();const X=termX();if(X)X.focus();else{const el=$('termin');if(el)el.focus({preventScroll:true})}return}
  if(tool==='termkey')return termSend(termMod(TERM_KEYS[+x.dataset.i][1]));
  if(tool==='termenter'){const el=$('termin');const v=el?el.value:'';if(el)el.value='';return termSend((v.length===1?termMod(v):v)+'\n')}
  if(tool==='termcopy'){try{const X=termX(),t=termOn();await navigator.clipboard.writeText(String(getSelection()||'')||(X&&X.getSelection())||(t&&t.text)||'');termSaid('Copied.')}catch(e){termSaid('Copy is not allowed here: hold the text to select it.')}return}
  if(tool==='termpaste'){try{const v=await navigator.clipboard.readText();const X=termX();if(X){X.paste(v);X.focus();return}const el=$('termin');if(el){el.value+=v;el.focus()}}catch(e){termSaid('Paste is not allowed here: hold the terminal and paste.')}return}
}
