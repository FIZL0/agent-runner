/* F98: a pitch's Not this, folded open in place: all of it or one change, its task reopened or dropped */
function pitchNo(n,i){
  const xs=n.changes||[], sure=String(S.sure||'');
  const row=(tid,title)=>{const at=how=>`pitch:${n.id}:${how}:${tid}`;
    return `<div class="small ell">${esc(title)}</div><div class="btns">${['reopen','drop'].map(how=>`<button class="btn" data-pitchno="${i}" data-how="${how}" data-tid="${esc(tid)}">${how==='drop'?'Undo and drop':'Undo and reopen'}</button>`).join('')}</div>`
      +['reopen','drop'].map(how=>sure===at(how)?sureHTML(`Undo ${tid||'all of it'} here and ${how} ${tid?'its task':'the tasks'}?`,`undo and ${how}`,`data-pitchno="${i}" data-how="${how}" data-tid="${esc(tid)}"`):'').join('')};
  return (xs.length>1?row('','All of it'):'')+xs.map(x=>row(x.id,`${x.id} · ${x.title}`)).join('')}
/* F162: an item's buttons, the same on its card and in its popup: its answers, Later, Chat, Drop and Open */
function needBtns(n,i,more=''){
  const open=a=>a?`<a class="btn" href="${esc(a)}" target="_blank" rel="noopener" data-needres="${esc(n.id)}">Open ${I.ext}</a>`:'';  // F708: it resumes a suspended chat too
  if(n.label==='PITCH'){const on=!!(S.pitchOpen||{})[n.id], ask=!!(S.reviewOpen||{})[n.id];  // F444c: Ask…
    return `<div class="btns pitchbtns">${ansBtns(n)}<button class="btn" data-pitchopen="${i}" aria-expanded="${on}">${I.undo}Not this…</button><button class="btn" data-reviewopen="${i}" aria-expanded="${ask}">${I.ask}Ask…</button>${more}${restBtns(n,{need_chat:'chat'})}${open(n.url||(n.copy?tq('concept/'+encodeURIComponent(n.id)):''))}</div>${on?foldIn('pitch:'+n.id,pitchNo(n,i)):''}${ask?foldIn('review:'+n.id,reviewAskHTML(n,i,S.reviewAns,S.sure)):''}`}
  if(n.label==='PR')return `<div class="btns">${open(n.url)}</div>`;  // F420: a person merges it on GitHub, and then it clears
  if(n.label==='TOOL')return '';  // F168: nothing to answer, it clears once the tool is back
  if(needRows(n))return conceptPickHTML(n,i,more);  // F605; F870b2: every DECIDE and CONFIRM with answers
  return `<div class="btns">${needInputs(n).length?'':ansBtns(n)}${more}${restBtns(n)}${n.frame?'':open(needPage(n))}${n.devices?needDevices(n):''}</div>${actSure(n.acts,n.id)}`;
}
/* F605: a concept's options as lettered rows (letter, short name, one grey line; ★ on the recommended one): a tap
   selects a row and the one main button follows ("Go with B"); at most OPT_SHOWN rows, the recommended and the
   selected among them, then "Show N more"; Later, Chat and ⋯ (Drop, Open) as icon buttons */
const OPT_SHOWN=4;
/* F870b2: one way to answer: a concept, and every DECIDE and CONFIRM with answers (a pick sheet keeps its own), draws the rows */
const needRows=n=>!!n&&(n.label==='CONCEPT'||(n.label==='DECIDE'||n.label==='CONFIRM')&&!n.picks)&&!needInputs(n).length&&(n.acts||[]).some(isAnswer);
/* F870b2: the popup's reply field of an item with rows is folded behind 'Something else', open once asked or holding words */
const replyShown=n=>!needRows(n)||n.label==='CONCEPT'||!!(S.replyOpen||{})[n.id]||!!String(S.f[askField(n.id)]||'');
if(typeof document!=='undefined')document.addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('[data-replyopen]');if(!x||!x.dataset)return;
  const id=x.dataset.replyopen;S.replyOpen={...(S.replyOpen||{}),[id]:true};
  if(!(S.sheet==='need'&&S.sheetArg===id))needOpen(id);else render(true);
  const f=$('sheet').querySelector(`[data-f="${CSS.escape(askField(id))}"]`);if(f)f.focus()});
const optLetter=j=>(j>=26?optLetter(Math.floor(j/26)-1):'')+String.fromCharCode(65+j%26);
const optShort=s=>String(s||'').replace(/^\s*(?:option\s+)?[A-Z]{1,2}\s*[·:.)\-–—]\s*/i,'').replace(/\s*[(\[—–-]*\s*recommended\s*[)\]]?\s*$/i,'').replace(/\s*★\s*/g,' ').trim()||String(s||'');
function optRows(n){
  const ks=(n.acts||[]).filter(isAnswer), as=n.answers||[];
  return ks.map((k,j)=>{const r=(n.rows||[])[j]||{}, a=as[j]||{}, raw=r.name||a.label||(n.labels||{})[k]||'', nm=optShort(raw), lt=typeof optLabelAt==='function'?optLabelAt(raw,j):optLetter(j);
    /* B979: a bare letter ('A', the fallback answer) is no name: the row shows its letter once; B1209: the page's own letter */
    return {key:k,lt,name:nm.replace(/\s*\(recommended\)$/i,'').trim().toUpperCase()===lt?'':nm,line:r.line||[a.plus?'+ '+a.plus:'',a.minus?'− '+a.minus:''].filter(Boolean).join(' · '),rec:r.rec!=null?!!r.rec:a.rec!=null?!!a.rec:/recommended/i.test(a.label||'')}});
}
function conceptPickHTML(n,i,more=''){
  const rs=optRows(n), id=esc(n.id), rec=rs.findIndex(r=>r.rec), got=(S.optSel||{})[n.id], sel=got!=null&&got<rs.length?got:rec>=0?rec:0;
  const all=!!(S.optMore||{})[n.id]||rs.length<=OPT_SHOWN, must=[...new Set([rec,sel].filter(w=>w>=0))];
  let shown=rs.map((r,j)=>j);
  if(!all){shown=shown.slice(0,OPT_SHOWN);for(const w of must)if(!shown.includes(w)){const at=shown.map((x,p)=>p).reverse().find(p=>!must.includes(shown[p]));shown[at]=w}shown.sort((a,b)=>a-b)}
  const row=j=>optRowHTML('data-optsel',id,j,rs[j],sel);  // F633: the row a chat's question card draws too
  const left=rs.length-shown.length, s=rs[sel]||{};
  const rest=(n.acts||[]).filter(k=>!isAnswer(k)&&!needCorner(k)), ic={need_chat:['ask','Chat']};  // F840b: Later is in the card's corner
  const icons=rest.filter(k=>ic[k]&&controlOf(k)).map(k=>`<button class="icon${ctlBusy(k,n.id)?' busy':''}" data-ctl="${esc(k)}" data-tid="${id}" aria-label="${esc(ic[k][1])}" title="${esc(ic[k][1])}">${I[ic[k][0]]||''}</button>`).join('');
  const page=needPage(n), menuOn=!!(S.optMenu||{})[n.id], other=rest.filter(k=>!ic[k]);
  const menu=other.length||page?`<button class="icon" data-optmenu="${id}" aria-expanded="${menuOn}" aria-label="More" title="More">${I.dots}</button>`:'';
  const fold=menuOn?`<div class="btns tight" data-k="optmenu:${id}">${actBtns(other,n.id,n.labels)}${page?`<a class="btn" href="${esc(page)}" target="_blank" rel="noopener">Open ${I.ext}</a>`:''}</div>`:'';
  return `<div class="optrows" role="group" aria-label="Its options">${shown.map(row).join('')}${left>0?`<button class="optrow optmore" data-optmore="${id}">Show ${left} more</button>`:''}</div>
    <div class="btns optgo"><button class="btn pri${ctlBusy(s.key,n.id)?' busy':''}" data-ctl="${esc(s.key||'')}" data-tid="${id}">Go with ${s.lt||optLabelAt('',sel)}</button>${more}</div>
    <div class="btns optquiet">${n.label==='CONCEPT'?'':`<button class="btn quiet" data-replyopen="${id}" aria-expanded="${!!(S.replyOpen||{})[n.id]}">Something else</button>`}<span class="grow"></span>${icons}${menu}</div>${fold}${actSure(n.acts,n.id)}`;
}
/* F411: an item's page: its link, or the run page's own copy of a pick sheet with no claude.ai page */
const needPage=n=>n.url||(n.page?tq(n.page):'');
const needCard=(n,i)=>(c=>card(c+needTap(n,S.snap.kinds)+conceptQuestionHTML(n,needBtns(n,i)),c?'need hascorner':'need',`data-k="need:${esc(n.id)}"`))(needCornerHTML(n));  // F840b: Later and Runner decides in its corner
/* F162: the popup of one Needs you item: everything about it, its answers always on screen at the foot */
const needOf=id=>((S.snap&&S.snap.needs)||[]).find(n=>n.id===id);
const shotUrl=s=>tq('shot/'+s.src.split('/').map(encodeURIComponent).join('/'));
const askField=id=>'askre:'+id;
const askTask=id=>!/^(tool-|pr-|pitch)/.test(id);
function askFold(key,label,got){
  const on=!!S.askFold[key];
  return `<button class="fold" data-k="askfold:${key}" data-askfold="${key}" aria-expanded="${on}"><span class="grow"><b>${label}</b></span><span class="chev">${I.chev}</span></button>${on?foldIn('ask:'+key,`<div class="asktext">${!got?'<div class="small">Loading…</div>':got.err?`<div class="small v-bad">${esc(got.err)}</div><div class="btns"><button class="btn" data-askload>Retry</button></div>`:md(got.text)||'<div class="small">There are no words of it.</div>'}</div>`):''}`;
}
/* F162a2: only when there are words of the agent */
function askWhyFold(id){const got=(S.askWhy||{})[id];return got&&got.text?askFold('why','Why it waits',got):''}
/* F189: a picture opens out of its thumbnail and goes back into it, and the sheet's edges, title and foot move with it.
   SHOT: what moves over or on the sheet now, and the scroll place Back returns to */
const SHOT={ghost:null,n:-1,clip:null,at:0}, SHOT_MO={ease:'--spring-soft'};
function shotEnd(){
  const {ghost,clip}=SHOT;SHOT.ghost=SHOT.clip=null;
  if(ghost)ghost.remove();
  if(clip){clip.onfinish=null;clip.cancel();$('sheet').style.paddingTop=$('sheet').style.paddingBottom=''}
}
/* where a thing is seen now: its box less its clip-path, so a new motion starts from there */
function shotSeen(el){
  const r=el.getBoundingClientRect(), m=/^inset\(([^)]*?)( round [^)]*)?\)$/.exec(getComputedStyle(el).clipPath||''), v=m?m[1].trim().split(/\s+/):['0px'];
  const k=el.offsetWidth?r.width/el.offsetWidth:1, side=i=>{const x=v[i]??v[i-2]??v[0];return Math.max(0,parseFloat(x)*(x.endsWith('%')?(i%2?r.width:r.height)/100:k))};
  return{left:r.left+side(3),top:r.top+side(0),right:r.right-side(1),bottom:r.bottom-side(2)};
}
/* the part of a box that the sheet shows: not what is under its foot */
function shotCut(b){
  const v=shotSeen($('sheet')), f=$('sheet').querySelector('.askfoot'), low=f?Math.min(v.bottom,f.getBoundingClientRect().top):v.bottom;
  const c={left:Math.max(b.left,v.left),top:Math.max(b.top,v.top),right:Math.min(b.right,v.right),bottom:Math.min(b.bottom,low)};
  return c.right>c.left&&c.bottom>c.top?c:null;
}
/* the frame that draws a whole picture laid out at box to as the box seen: as large as covers it, the rest clipped */
function shotFrame(to,seen,round){
  const W=to.right-to.left, H=to.bottom-to.top, w=seen.right-seen.left, h=seen.bottom-seen.top, s=Math.max(w/W,h/H);
  const cx=(W-w/s)/2, cy=(H-h/s)/2;
  return{transform:`translate(${(seen.left+seen.right-to.left-to.right)/2}px,${(seen.top+seen.bottom-to.top-to.bottom)/2}px) scale(${s})`,clipPath:`inset(${cy}px ${cx}px round ${round/s}px)`};
}
const shotThumb=i=>$('sheet').querySelector(`[data-shot="${i}"]`);
const shotBig=()=>$('sheet').querySelector('.shotbig img');
function shotGo(i){
  MO.folded=0;const sh=$('sheet');scrollStop(sh);
  const open=i>=0, old=S.askShot, go=()=>{
    if(open)SHOT.at=sh.scrollTop;
    S.askShot=i;render(true);sh.scrollTop=open?0:SHOT.at};
  if(calm()||!sh.animate){shotEnd();go();return}
  const parts=()=>[...sh.querySelectorAll('.asktop,.asktop+.small,.askfoot')].map(el=>[el,el.getBoundingClientRect()]);
  const box=shotSeen(sh), was=parts(), big0=!open&&shotBig(), from=open?SHOT.n===i&&SHOT.ghost||shotThumb(i):big0&&big0.complete&&big0.offsetHeight?big0:null;
  const seen=from&&(open&&from===SHOT.ghost?shotSeen(from):shotCut(shotSeen(from)));
  const round=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--r-m'))||0;
  const src=big0&&seen?big0.cloneNode():null, size=src&&[big0.offsetWidth,big0.offsetHeight];
  const pic=open&&from&&(from.naturalWidth?from:from.querySelector('img')), size0=pic&&pic.naturalWidth?[pic.naturalWidth,pic.naturalHeight]:null;
  shotEnd();go();
  const big=open&&shotBig();
  if(big&&!big.complete&&size0){  // not decoded yet: it takes its room at once, so the sheet is measured right
    Object.assign(big.style,{width:size0[0]+'px',aspectRatio:size0.join('/')});
    big.addEventListener('load',()=>{big.style.width=big.style.aspectRatio=''},{once:true})}
  const now=sh.getBoundingClientRect(), t=now.top-box.top, b=box.bottom-now.bottom;
  shotEdges(sh,t,b);
  parts().forEach(([el,r],j)=>{const w=was[j]&&was[j][1], y=w?w.top-r.top:0;if(w&&Math.abs(y)>=1&&w.bottom>box.top&&w.top<box.bottom)glideTo(el,0,y,SHOT_MO)});
  for(const el of sh.querySelectorAll('.askbody>:not(.shotbig)'))moAnim(el,[{opacity:0},{opacity:1}],{ease:'--ease',dur:'--dur'});
  if(!seen)return;
  if(open){
    const grow=()=>{
      if(!big.isConnected||!big.offsetHeight)return;
      const to=big.getBoundingClientRect();
      moAnim(big,[shotFrame(to,seen,round),{transform:'none',clipPath:`inset(0px round ${round}px)`}],SHOT_MO);
    };
    if(big)if(big.complete||size0)grow();else big.addEventListener('load',grow,{once:true});
    return;
  }
  const thumb=shotThumb(old), to=thumb&&shotCut(thumb.getBoundingClientRect());if(!to)return;
  /* a copy goes back, over the sheet: the thumbnail clips what is in it */
  src.className='shotfly';src.setAttribute('aria-hidden','true');src.alt='';
  const w=size[0], h=size[1], at={left:0,top:0,right:w,bottom:h};
  Object.assign(src.style,{width:w+'px',height:h+'px'});
  document.body.appendChild(src);
  const a=moAnim(src,[shotFrame(at,seen,round),shotFrame(at,to,round)],{...SHOT_MO,fill:'forwards'});
  if(!a){src.remove();return}
  SHOT.ghost=src;SHOT.n=old;a.onfinish=()=>{if(SHOT.ghost===src)SHOT.ghost=null;src.remove()};
  moAnim(thumb,[{opacity:0},{opacity:0}],SHOT_MO);
}
/* the sheet's box grew or shrank by t at its top and b at its foot: a clip goes over it, with room kept for what it lost */
function shotEdges(sh,t,b){
  if(Math.abs(t)<1&&Math.abs(b)<1)return;
  const cs=getComputedStyle(sh), px=n=>Math.max(0,n)+'px', round=cs.borderRadius||'0px';
  if(t>0)sh.style.paddingTop=parseFloat(cs.paddingTop)+t+'px';
  if(b>0)sh.style.paddingBottom=parseFloat(cs.paddingBottom)+b+'px';
  const a=moAnim(sh,[{clipPath:`inset(${px(-t)} 0px ${px(-b)} 0px round ${round})`},{clipPath:`inset(${px(t)} 0px ${px(b)} 0px round ${round})`}],SHOT_MO);
  SHOT.clip=a||{cancel(){}};
  if(a)a.onfinish=shotClip;else shotEnd();
}
function shotClip(){SHOT.clip=null;$('sheet').style.paddingTop=$('sheet').style.paddingBottom=''}
/* B222a: no typed word is in its markup: keepFields() and sheetDraw() put it back */
function needSheet(){
  const n=needOf(S.sheetArg);if(!n)return '';
  const i=S.snap.needs.indexOf(n), d=needD(n), big=d.shots[S.askShot], rep=needReplies(n), f=askField(n.id), said=S.giveSaid&&S.giveSaid.id===n.id?S.giveSaid:{}, secure=window.isSecureContext!==false;
  const body=big?`<button class="shotbig" data-shotclose aria-label="Back to the details"><img src="${esc(shotUrl(big))}" alt="${esc(big.caption||'Picture')}"></button>${big.caption?`<p class="small">${esc(big.caption)}</p>`:''}`
    :`${needBody(n,shotUrl,giveHTML(n,{secure,...said,done:giveDone(n,said,secure)})+sudoHTML(n,{secure,...(S.sudo&&S.sudo.id===n.id?S.sudo:{})}),S.askFold.text,I.chev)}${n.frame&&typeof conceptQuestionHTML==='function'?conceptQuestionHTML(n,''):''}${askTask(n.id)?askWhyFold(n.id)+(needText(n)?'':askFold('task','Full task',(S.askText||{})[n.id])):''}`;
  const foot=needInputs(n).length?`<div class="askfoot end" data-k="askfoot">${needBtns(n,i)}</div>`:n.label==='TOOL'||n.label==='PR'?'':`<div class="askfoot" data-k="askfoot">${replyShown(n)?`<input class="fld" data-f="${esc(f)}" aria-label="${rep?'Your reply':'A note with your answer'}" placeholder="${rep?'Your reply':'Add a note (optional)'}" autocomplete="off">`:''}${needBtns(n,i,rep&&replyShown(n)?`<button class="btn ${answerOpts(n).length?'':'pri'}" data-reply="${esc(n.id)}">Reply</button>`:'')}</div>`;
  /* F870b1: the kind and age line carries the corner icons and Close; the question, then the job, get the whole width below it */
  return `<div class="asktop askstack"><div class="askbar"><div class="small grow">${askChip(n,S.snap.kinds)?askChip(n,S.snap.kinds)+' ':''}<span class="asklab">${esc(needLab(n))}</span>${n.age?` · ${esc(n.age)}`:''}${askChip(n)?'':` · ${esc(n.id)}`}</div>${big?'<button class="btn" data-shotclose>Back</button>':needCornerHTML(n)+'<button class="btn" data-closesheet>Close</button>'}</div>${needTopicFirst(n,needTitle(n))?`<h2>${esc(needTitle(n))}</h2><div class="askq">${needHead(n)}</div>`:`<h2>${needHead(n)}</h2>${needTitle(n)?`<div class="small">${esc(needTitle(n))}</div>`:''}`}</div>
    <div class="askbody">${body}</div>${foot}`;
}
/* F175a: Done on an item with inputs, under its fields. A field may be gone meanwhile (the item changed): its words show here */
function giveDone(n,said,secure){
  const xs=needInputs(n), off=!secure&&xs.some(x=>x.kind==='secret'), here=xs.some(x=>x.key===said.field&&(x.kind!=='secret'||secure));
  return `<div class="give">${said.out&&!here?`<div class="small v-bad" role="alert">${esc(said.out)}</div>`:''}${S.sure==='give:'+n.id&&said.confirm?sureHTML(said.confirm,'send it',`data-give="${esc(n.id)}"`):`<div class="btns"><button class="btn pri${S.giving===n.id?' busy':''}" data-give="${esc(n.id)}" ${off?'disabled':''}>Done</button></div>`}</div>`;
}
/* a secret typed for another item than `id` goes; `all`: every word typed for `id` goes, and its fields */
function giveForget(id,all){
  for(const k of Object.keys(S.f))if(all?k.startsWith(`give:${id}:`)||k.startsWith(`givesec:${id}:`):k.startsWith('givesec:')&&!(id&&k.startsWith(`givesec:${id}:`)))delete S.f[k];
  const el=$('sheet');
  for(const x of el.querySelectorAll('[data-f^="give"]')){
    const f=x.dataset.f;
    if(all?f.startsWith(`give:${id}:`)||f.startsWith(`givesec:${id}:`):f.startsWith('givesec:')&&!(id&&f.startsWith(`givesec:${id}:`))){x.value='';if(all){x.remove();el._h=''}}
  }
}
/* straight to the run, never through the outbox, which a browser keeps */
async function giveSend(id,confirm){
  const n=needOf(id);if(!n||S.giving)return;
  const values=Object.fromEntries(needInputs(n).map(x=>[x.key,S.f[giveField(id,x)]||'']));
  S.giving=id;S.giveSaid={};S.sure=null;render(true);
  let j;
  try{const r=await fetch(tq('give'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({tid:id,values,confirm})});j=await r.json()}
  catch(e){j={ok:false,out:'Could not reach the run page. Nothing is known to be sent; try again.'}}
  S.giving='';
  const open=S.sheet==='need'&&S.sheetArg===id;
  if(j.ok){
    S.gone=goneMark(S.gone,j,Date.now());S.snap.needs=S.snap.needs.filter(x=>x.id!==id);
    if(open)closeSheet();
    giveForget(id,true);toast(answerSaid(j,id,'sent'));render(true);return}
  if(!open){if(!j.confirm)toast(plainOut(j,`${id} was not sent`),true);render(true);return}
  if(j.confirm){S.giveSaid={id,confirm:j.confirm};S.sure='give:'+id}
  else S.giveSaid={id,field:j.field||'',out:plainOut(j,'That was not sent.')};
  render(true);
  const el=j.confirm?$('sheet').querySelector('[data-give][data-sure]'):[...$('sheet').querySelectorAll('[aria-invalid]')][0];
  if(el){kbReveal(el,true);el.focus({preventScroll:true})}
}
/* F797: 'Run them for me': the password goes once, then its field is emptied; the answer stays on the item */
async function sudoRun(id){
  if(S.sudo&&S.sudo.busy)return;
  const k=`givesec:${id}:sudo`, password=S.f[k]||'';
  S.sudo={id,busy:true};render(true);
  let j;
  try{const r=await fetch(tq('sudo-steps'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({tid:id,password})});j=await r.json()}
  catch(e){j={ok:false,out:'Could not reach the run page. Nothing is known to have run.'}}
  delete S.f[k];const el=$('sheet').querySelector(`[data-f="${k}"]`);if(el)el.value='';
  S.sudo={id,busy:false,res:j};render(true)}
async function askLoad(id){
  if(!askTask(id))return;
  const one=async(path,key)=>{let got;
    try{const j=await (await fetch(tq(path+encodeURIComponent(id)))).json();got=j.ok?{text:j.text}:{err:plainOut(j,'It could not be read')}}
    catch(e){got={err:'Could not reach the run page'}}
    S[key]={...(S[key]||{}),[id]:got};if(S.sheet==='need'&&S.sheetArg===id&&S.askFold[key==='askWhy'?'why':'task'])MO.folded=Date.now();render(true)};
  await Promise.all([one('why/','askWhy'),one('task/','askText')]);
}
/* F708: opening an item whose chat is suspended resumes that chat, once per page load: its Chat then opens it */
const NEED_RESUMED=new Map(), NEED_RESUME_AGAIN=60000;  // chat -> when it was last asked to resume; again after a minute
function needResume(n){const c=n&&n.chat==null&&n.chat_off!=null?'c'+n.chat_off:'';if(!c||Date.now()-(NEED_RESUMED.get(c)||0)<NEED_RESUME_AGAIN)return;NEED_RESUMED.set(c,Date.now());
  outbox('resume_chat',{chat:c},{res:c,say:`Resume the chat about ${n.id}`})}
if(typeof document!=='undefined')document.addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('[data-needres]');if(x&&x.dataset&&x.dataset.needres)needResume(needOf(x.dataset.needres))});  // the link still opens
function needOpen(id){if(!needOf(id))return;needResume(needOf(id));shotEnd();S.askShot=-1;S.askFold={why:true};S.giveSaid={};openSheet('need',id);askLoad(id);conceptOpened(id)}
function needReply(id){
  const n=needOf(id), text=String(S.f[askField(id)]||'').trim();if(!n)return;
  if(!text)return toast('Write your reply first',true);
  outbox('answer',{tid:id,text},{need:id,say:`${id} · replied “${text}”`});
}
/* F85: a task's row: one line; a tap folds its whole text (plan ID) open in place, or `lead` in the text's place. F426b: one
   row of a `list` is open (S.taskOpen[list], its id); a row inside another ('wait:V1') has keys of its own */
