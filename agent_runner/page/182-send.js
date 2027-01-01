/* --- doing things ------------------------------------------------------------------------------------------ */
/* B212: on touch a script's focus brings no keyboard, so open() gives none (about() does, in the tap) and drops one left from
   the box before; not when a starting chat gets its name (named): its box may be in use */
function open(n,named){if(S.ren&&!named)renameLeave(n);const resp=/^\+response:/.test(n);if(resp)responseOpen(n);if(TOUCH()&&(!isNew(n)||resp)&&!named&&typingIn(document.activeElement))document.activeElement.blur();const quiet=!!S.quiet&&S.quiet===S.thread;S.quiet='';S.thread=n;if(!isNew(n))S.ctx=null;S.drawer=false;S.sheet='';S.sure=null;loadFeed(n);render(true);if(!quiet&&!TOUCH())setTimeout(()=>document.querySelector('[data-in]')?.focus({preventScroll:true}),50)}  // B177: not for a stand-in a reload opened
/* F927: 'status' (the run pill, old Running now links) opens Work at its Running now section */
function goView(v){if(v==='status'){S.workJump='now';S.workPage='now'}if(S.view==='home'&&!S.thread&&viewOf(v)==='talk'&&S.atts&&S.atts.home)S.atts=attsMove(S.atts,'home','talk');S.view=viewOf(v);S.thread=null;S.ctx=null;S.drawer=false;S.sheet='';S.sure=null;render(true);if(S.view==='settings')loadSettings();if(S.view==='tools')loadTools()}  // B856: Home's attachments go along to Talk
/* by: the button that was pressed; none for a key, so an empty Enter never forces (F190c) */
async function send(by){
  const ta=document.querySelector('[data-in]');const text=(ta?.value||'').trim();
  const key=boxKey(), atts=S.atts[key]||[];  // B182: this box's own
  if(sendWaits(atts)){if(!sendAfterUploads.on[key]){sendAfterUploads.on[key]=1;toast('Sending once the upload finishes…');sendAfterUploads(key,atts)}return}  // F589
  const paths=attPaths(atts);  // F587: a ref'd picture's path with its ref
  if(by&&ta&&by.classList.contains('force')&&sendNow(ta)==='force')return forceQueued(key,S.thread);
  if(!text&&!paths.length)return;
  sentMark(text);
  if(!S.thread&&S.view==='talk'){  // F93; F83: out of the box at once, back in it if it did not go
    histAdd(key,text);HI.i=null;store.set(DRAFT_KEY(key),'');if(ta)ta.value='';delete S.atts[key];
    if(!await talkSend(compose(null,text,paths))){if(!store.get(DRAFT_KEY(key)))store.set(DRAFT_KEY(key),text);if(atts.length)S.atts[key]=[...atts,...(S.atts[key]||[])];render(true)}return}
  const ctx=S.ctx, to=S.thread||'';
  if(ctx&&ctx.kind==='concept'){const c=(S.snap.concepts||[]).find(x=>(x.concept||x.id)===ctx.id);if(c&&c.lead)ctx.lead=c.lead}  // B219a: its page as it is now, not as a kept view has it
  if(ctx&&ctx.kind==='response'&&!responseOf(to))return toast(S.snap.at?'This response is no longer kept, or a chat about it was started':'Still loading: try again in a moment',true);  // F425b: the words stay
  const msg=compose(ctx,text,paths);
  histAdd(key,text);HI.i=null;  // B120: Up brings it back
  store.set(DRAFT_KEY(key),'');if(ta)ta.value='';
  delete S.atts[key];
  if(ctx&&ctx.kind==='chat')chatDraftsSet(chatDraftDrop(S.drafts,to));  // F607: its first message: no longer a draft
  const rq=sendReq(ctx,to,msg);
  if(rq.name!=='chat_to'){newChat(rq.name,rq.args,ctx?ctx.label:text||`${paths.length} attachment(s)`,msg);return}  // B139, F176
  // F137: out of the box at once, a pending message until chat_to answers (obDone), red with Retry if it fails
  // F190a: never with force: while it works, the session queues the message; F190c: a second press forces, after a delay
  sendHold(key,SEND_HOLD);
  if(FD.shown){feedRest();sendFly()}  // the session draws it itself; while it works, feedQueued shows it queued (B1211)
  questionOn.send(to,msg,(msg,more)=>outbox('chat_to',{text:msg,to,...(FD.n===to&&FD.foot&&FD.foot.text?{unsent:true}:{})},{text,key,say:`To ${threadTitle(to)}: ${text||paths.length+' attachment(s)'}`,...more}));  // F192a2
}
/* F137: a new chat opens at once as a stand-in ('@cid') that takes messages; new_control starts it without
   waiting, and its messages go once it has a name. B139: ask, its first message, shows in the stand-in. */
function newChat(name,args,say,ask){const known=chats().map(c=>c.name), it=outbox(name,{...args,wait:false},{newchat:true,say,...(ask?{ask}:{})});
  S.waitNew={known,at:Date.now(),ph:'@'+it.cid};open('@'+it.cid)}
/* F209c1: a Needs you or Concepts row's Chat opens the open chat about it (its 'chat'), when the chat list still has it */
function chatOpenOf(r){const v=r&&r.chat!=null?String(r.chat):'', n=v&&(/^c/.test(v)?v:'c'+v);if(!n||!chats().some(c=>c.name===n))return false;if(S.sheet)closeSheet();open(n);return true}
function chatRowOf(id){return (S.snap.needs||[]).find(x=>x.id===id)||(S.snap.concepts||[]).find(x=>(x.concept||x.id)===id)}
/* F172: a card's Chat opens its new chat view; the session starts with the first message (send) */
function about(a){
  const [k,v]=[a.split(':')[0],a.slice(a.indexOf(':')+1)];
  if(a==='new')S.ctx={kind:'new',label:'Add a task'};
  else if(a==='newconcept')S.ctx={kind:'newconcept',label:'New concept'};
  else if(k==='concept'){const c=S.snap.concepts[+v];if(!c||chatOpenOf(c))return;S.ctx={kind:'concept',id:c.concept||c.id,title:c.title,label:c.title||c.concept,lead:c.lead}}
  else if(k==='republish'){S.ctx={kind:'concept',id:v,label:v};open(ctxKey(S.ctx));const t=document.querySelector('[data-in]');if(t&&!t.value.trim()){t.value=REPUBLISH_ASK;store.set(DRAFT_KEY(boxKey()),t.value);if(typeof grow==='function')grow(t)}if(t)kbFocus(t);return}  // B1062: a concept with no page kept
  else if(k==='setting'){const x=settingOf(v);if(!x)return;S.ctx={kind:'setting',id:`[${x.table}] ${x.key}`,title:x.name,label:x.name}}
  else if(k==='plan'){const q=S.snap.queue.concat(S.snap.shelved||[]).concat(mergeRows(S.snap),working_().map(s=>({id:s.task,title:s.title}))).find(x=>x.id===v);if(!q)return;S.ctx={kind:'plan',id:q.id,title:q.title,label:`${q.id} ${q.title}`}}
  else if(a==='settings')S.ctx={kind:'settings',label:'Ask about my settings'};  // F449: a first message ready to edit, sent only on Send
  else if(a==='audit')S.ctx={kind:'audit',label:'Audit'};  // F630: grill the codebase, first message ready to send
  else return;
  open(ctxKey(S.ctx));const ta=document.querySelector('[data-in]');
  if((a==='settings'||a==='audit')&&ta&&!ta.value.trim()){ta.value=a==='audit'?AUDIT_ASK:SETTINGS_ASK;store.set(DRAFT_KEY(boxKey()),ta.value);if(typeof grow==='function')grow(ta)}
  if(ta)kbFocus(ta);  // in the tap itself, so a phone's keyboard comes
}
async function upload(file,ta){
  const l=S.atts[boxKey()]=S.atts[boxKey()]||[], pic=(file.type||'').startsWith('image/'), ref=pic&&!!(ta&&ta.setRangeText);  // F587: a pasted picture: a ref in the words
  const it={name:ref?attRefName(file.name||'image.png',l.map(a=>a.name)):file.name||'file',...(ref?{ref:true}:{})};l.push(it);let up;Object.defineProperty(it,'up',{value:new Promise(r=>up=r)});  // F589: not kept, not copied
  if(ref){const s=`[${it.name}]`, a=ta.selectionStart||0, pad=a&&!/\s/.test(ta.value[a-1])?' ':'';ta.setRangeText(pad+s,a,ta.selectionEnd||a,'end');store.set(DRAFT_KEY(boxKey()),ta.value);if(typeof grow==='function')grow(ta)}
  if((file.type||'').startsWith('image/')){const r=new FileReader();r.onload=()=>{it.thumb=r.result;render(true)};r.readAsDataURL(file)}
  render(true);
  try{const r=await fetch(tq('upload?name='+encodeURIComponent(it.name)),{method:'POST',headers:{'Content-Type':file.type||'application/octet-stream'},body:file});
    const j=await r.json();if(j.ok)it.path=j.path;else{it.err=j.out||'upload failed';toast(it.err,true)}}
  catch(e){it.err=plainErr(e);toast(`Upload failed: ${it.err}`,true)}
  render(true);up();
}
/* F589: a send pressed while an upload runs waits for it: then it sends what the box holds, or says an upload failed and keeps the draft */
async function sendAfterUploads(key,atts){
  await Promise.all(atts.map(a=>a.up).filter(Boolean));delete sendAfterUploads.on[key];
  const l=S.atts[key]||[];
  if(l.some(a=>a.err))return toast('An attachment did not upload, so the message was not sent: it stays in the box',true);
  if(boxKey()!==key)return toast('Not sent: another chat was opened while the attachments uploaded; the message waits in its box',true);
  send();
}
sendAfterUploads.on={};  // the boxes whose send waits

/* F189b: the key row opens or closes over the message box: what stands above it goes to its new place, the session's frame with it */
function keysToggle(){
  const d=$('dock'), h=d.offsetHeight, was=feedTop(), old=d.querySelector('.keys'), r=old&&old.getBoundingClientRect();keysFlip();render(true);
  const by=d.offsetHeight-h, row=d.querySelector('.schips'), keys=d.querySelector('.keys');if(!by||calm())return;
  if(row)glideTo(row,0,by,FOLD_MO);
  if(keys)moAnim(keys,[{transform:`translateY(${by}px)`,opacity:0},{transform:'none',opacity:1}],FOLD_MO);
  if(!keys&&old){  // a copy goes down behind the box and fades
    const g=old.cloneNode(true), e=d.getBoundingClientRect();g.classList.add('gone0');g.setAttribute('aria-hidden','true');g.inert=true;
    for(const x of g.querySelectorAll('*'))for(const k of Object.keys(x.dataset))delete x.dataset[k];
    Object.assign(g.style,{left:r.left-e.left+'px',top:r.top-e.top+'px',width:r.width+'px'});d.prepend(g);
    const a=moAnim(g,[{transform:'none',opacity:1},{transform:`translateY(${-by}px)`,opacity:0}],{...FOLD_MO,fill:'forwards'});a.onfinish=a.oncancel=()=>g.remove();
  }
  if(was!=null){feedPlace();feedGrow(was-feedTop())}
}
/* F588: a picture's preview above the message box opens full size over the page; a tap, Esc or Back closes it, the draft as it was */
function attView(src){
  if(document.querySelector('.attview'))return;
  const v=document.createElement('div');v.className='attview';v.setAttribute('role','dialog');v.setAttribute('aria-label','Picture');
  v.innerHTML=`<img src="${esc(src)}" alt="">`;document.body.append(v);
  history.pushState({attview:1},'');
  const shut=back=>{if(!v.isConnected)return;v.remove();removeEventListener('popstate',pop);removeEventListener('keydown',key,true);if(!back&&history.state&&history.state.attview)history.back()};
  const pop=()=>shut(true), key=e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();shut()}};
  addEventListener('popstate',pop);addEventListener('keydown',key,true);v.addEventListener('click',()=>shut());
}
addEventListener('click',e=>{const i=e.target.closest&&e.target.closest('.atts .att img');if(!i)return;e.preventDefault();e.stopPropagation();attView(i.src)},true);
/* F587: a ref deleted from the message box's words drops its attachment */
addEventListener('input',e=>{const ta=e.target;if(!ta.matches||!ta.matches('[data-in]'))return;const k=boxKey(), l=S.atts[k];if(!l)return;
  const kept=attRefsKept(ta.value,l);if(kept.length===l.length)return;if(kept.length)S.atts[k]=kept;else delete S.atts[k];render(true)});
