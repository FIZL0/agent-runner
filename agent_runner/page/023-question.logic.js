/* --- F192a1: the question card: the question the open chat's last answer ends on (/live's `ask`) ------------------ */
const QUESTION_HOLD=5000, QUESTION_AGAIN=500, QUESTION_LAND=10000;  // ms: an answer waits this long with Undo; a second tap on the same spot is not a new press; a sent message hides the card this long at most, /live knows by then
/* what stands above the box: 'held' (an answer waits, with Undo), 'ask' (the card), '' nothing. sent: the answer that went */
function questionState(ask,held,sent){
  if(held)return 'held';
  if(!ask||!ask.id||!(ask.options||[]).length)return '';
  return sent&&sent.id===ask.id&&!sent.back?'':'ask';
}
/* an answer that went, at a draw: while the outbox has it, it stands; once it is out, it either went (`at`: when the
   chat's last message went) or was discarded, which brings the card back */
function questionSent(sent,ob,at){
  if(!sent||sent.over||ob.some(x=>x.cid===sent.cid))return sent;
  return{...sent,over:true,back:!(at>=sent.at)};
}
/* has the person sent chat n words that it does not have yet? Unless they are about its question (F192a2), they answer its question, until /live says what is asked then */
const questionSpoke=(n,ob,pending,ago)=>ob.some(x=>x.name==='chat_to'&&x.args.to===n&&x.state!=='failed'&&!questionIsAbout(x.args.text)&&!questionIsAnswer(x.args.text))||ago<QUESTION_LAND&&pending.some(p=>p.state!=='failed'&&!questionIsAbout(p.text)&&!questionIsAnswer(p.text));  // F192b2: an answer to one of several leaves the others
/* may the held answer still go? Not once /live says the question is gone or another; with no word of it, it may */
const questionOpen=(live,id)=>!live||!live.ok||!!(live.ask&&live.ask.id===id)||(live.asks||[]).some(a=>a&&a.id===id);  // F192b2: or one of several
/* a question, as QN.gone (F192b, dismissed) and QN.min (F437a, minimized) have it */
const questionKey=(n,id)=>n+' '+id;
/* F437c: is the reader away from the bottom? o: up (px the history is scrolled from its end), off (px the frame is pulled),
   jump (the terminal itself is scrolled). was: they were; it takes more to go than to stay, so the edge does not flicker */
const QUESTION_EDGE=24, QUESTION_BACK=150;  // px; ms at the bottom before the card is back
const QUESTION_GROW=2000;  // F511: ms still at the bottom, with no touch, before the Decide pill grows back into the card
const questionFar=(was,o)=>!!o.jump||Math.max(o.up||0,o.off||0)>(was?1:QUESTION_EDGE);
/* the agent CLI's own Jump to bottom pill, on a screen too low for feedFoot to find its prompt: by its place, the middle,
   and its ground (lit), which the same words in an answer do not have */
const questionPill=(lines,cols,lit)=>lines.some((l,y)=>[...l.matchAll(FEED_PILL)].some(m=>{
  const at=feedCells(l.slice(0,m.index));return Math.abs(at-(cols-feedCells(m[0].trim())-2)/2)<1&&lit(y,at+2)}));
const questionIcon=d=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
const questionLabel=(o,ask)=>o.name+(o.rec?' (recommended)':'')+(questionTasks(ask,o)?` · queues ${questionTasksSay(questionTasks(ask,o))}`:'');
/* F192d2: how many stored tasks a tap on option o queues at once (/live's ask.tasks, F192d1); 0: it sends the answer */
const questionTasks=(ask,o)=>+(((ask||{}).tasks||{})[(o||{}).name])||0;
const questionTasksSay=k=>`${k} task${k===1?'':'s'}`;
/* F585: the popup bar, one for every popup card above a chat's box (question cards, the task card): its title, minimise (or,
   minimised, show) and ✕, which hides the card until something new comes for it. o: {id, title (HTML), count (HTML), min,
   what (the words after Minimize/Show/Close), hide/show/close (the data attributes of its buttons), row: [hide, show] (the
   bar's own tap, F496), minId: the id minimise names when not `id` (a row of questions minimises as one)}. Its tap toggles; a tap on ✕ (.pclose) only closes */
function popupBar(o){
  const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const min=!!o.min, id=e(o.id), say=(min?'Show ':'Minimize ')+o.what, svg=d=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
  const mid=o.minId===undefined?id:e(o.minId), row=o.row?` ${min?o.row[1]:o.row[0]}="${mid}"`:'';
  const tog=`<button type="button" class="icon" ${min?o.show:o.hide}="${mid}" aria-expanded="${min?'false':'true'}" aria-label="${say}" title="${say}">${svg(min?'M6 15l6-6 6 6':'M5 12h14')}</button>`;
  return `<div class="row pbar${min?'':' qtop'}${row?' qrow':''}"${row}><span class="grow ${min?'ell':'q'}">${o.title}</span>${o.count||''}${tog}<button type="button" class="icon pclose" ${o.close}="${id}" aria-label="Close ${o.what}" title="Close ${o.what}">${svg('M6 6l12 12M18 6L6 18')}</button></div>`;
}
/* many: the questions shown (F192b2); the minimized line counts them when there are several (F192c1) */
function questionHTML(n,ask,held,sent,min,many,at){
  const st=questionState(ask,held,sent);if(!st)return '';
  const i=min&&many&&many.length>1?(at>=0&&at<many.length?at:many.findIndex(a=>a.id===ask.id)):-1, count=i<0?'':questionNavHTML(i,many.length);
  const first=ask;if(i>=0&&st==='ask'&&many[i])ask=many[i];  // B1000: the minimized line shows the question stepped to; minimise still names the row's first
  if(st==='held')return `<div class="card qcard qheld" role="status" data-k="question:${esc(n)}" data-v="held"><div class="row"><span class="grow">${held.tasks?`Queueing ${questionTasksSay(held.tasks)} for “${esc(held.name)}”`:`Sending “${esc(held.name)}”`}</span><button type="button" class="btn" data-qundo="${esc(n)}">Undo</button></div></div>`;
  if(min)return `<div class="card qcard qmin" role="group" aria-label="Question, minimized" data-k="question:${esc(n)}" data-v="min:${esc(ask.id)}">${popupBar({id:ask.id,title:esc(ask.question),count:count,min:true,what:'question',hide:'data-qmin',show:'data-qshow',close:'data-qgone',row:['data-qrowmin','data-qrowshow'],minId:first.id})}</div>`;
  return `<div class="card qcard" role="group" aria-label="Question" data-k="question:${esc(n)}" data-v="${esc(ask.id)}">${popupBar({id:ask.id,title:esc(ask.question),count:'',min:false,what:'question',hide:'data-qmin',show:'data-qshow',close:'data-qgone',row:['data-qrowmin','data-qrowshow']})}${questionCardBody(ask)}${questionChatHTML(ask)}</div>`;
}
/* B956: of several questions, the one with a held answer leaves the row at once; a one-line strip above the box says what
   waits out the hold, with Undo, which brings its card back */
const questionUndoHTML=(n,held)=>`<div class="qundo row small" role="status" data-k="qundo:${esc(n)}" data-v="${esc(held.id)}"><span class="grow ell">${held.tasks?`Queueing ${questionTasksSay(held.tasks)} for “${esc(held.name)}”`:`Sending “${esc(held.name)}”`}</span><button type="button" class="btn" data-qundo="${esc(n)}">Undo</button></div>`;
/* which questions the row shows while an answer to one of them is held: the open ones, without the held one (B956) */
const questionRowAsks=(all,held,open)=>all.filter(a=>!(held&&held.of&&a.id===held.id)&&open(a));
/* --- F192b2: several questions, the row: one card each in a sideways swipe row, with a count ----------------------- */
// chat_question.py's answer_to reads a message that begins so as the answer to that one question alone (F192b1c)
const QUESTION_ANSWER='My answer to your question “', QUESTION_ANSWER_END='”: ';
const questionAnswered=(ask,text)=>QUESTION_ANSWER+ask.question+QUESTION_ANSWER_END+text;
const questionIsAnswer=text=>String(text||'').startsWith(QUESTION_ANSWER)&&text.includes(QUESTION_ANSWER_END);
const questionCount=(i,all)=>`${i+1} of ${all}`;
/* the row of the questions l of chat n, each a whole card with a ✕ (Dismiss question), and the count */
function questionRowHTML(n,l,held){
  const one=a=>`<div class="card qcard qone" role="group" aria-label="Question" data-k="question:${esc(n)}" data-v="${esc(a.id)}">${popupBar({id:a.id,title:esc(a.question),what:'question',hide:'data-qmin',show:'data-qshow',close:'data-qgone',row:['data-qrowmin','data-qrowshow'],minId:l[0].id})}${questionCardBody(a)}${questionChatHTML(a)}</div>`;
  return `<div class="qmany" data-k="questions:${esc(n)}" data-v="${esc(l.map(a=>a.id).join(' '))}"><div class="qswipe" role="region" aria-label="Questions">${l.map(one).join('')}</div><div class="qnavrow">${questionNavHTML(0,l.length)}</div></div>`;
}
/* B1000: the count with ‹ › beside it, which step back and forward (off at the ends); i: the card shown, of all */
function questionNavHTML(i,all){
  const b=(d,say,p)=>`<button type="button" class="icon qstep" data-qstep="${d}" aria-label="${say}" title="${say}"${(d<0?i<=0:i>=all-1)?' disabled':''}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${p}"/></svg></button>`;
  return `<span class="qnav">${b(-1,'Previous question','M15 6l-6 6 6 6')}<span class="qcount small" aria-live="polite">${questionCount(i,all)}</span>${b(1,'Next question','M9 6l6 6-6 6')}</span>`;
}
/* F601: stepping through the row. A swipe of dx, dy px from card i of all: the next or the one before, when it went far
   enough and more sideways than up or down */
const QUESTION_SWIPE=40;
const questionRowStep=(i,all,dx,dy)=>Math.abs(dx)<QUESTION_SWIPE||Math.abs(dx)<=Math.abs(dy)?i:Math.max(0,Math.min(all-1,i+(dx<0?1:-1)));
/* the card to show once the answer to id (of the row ids) went and left cards stay: the next one takes its place, else the last */
const questionRowNext=(ids,id,left)=>Math.max(0,Math.min(left-1,Math.max(0,ids.indexOf(id))));
