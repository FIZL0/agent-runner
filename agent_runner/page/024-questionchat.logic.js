/* --- F192a2: Chat about this on the question card: words about the open question that are not its answer ----------- */
// chat_question.py reads past the messages that begin so
const QUESTION_ABOUT='About your question “', QUESTION_NOT='” (not my answer): ';
/* how the box's words go to chat n (send()): as they are, until 095-question.js sets its questionGo() here */
const questionOn={send:(n,text,go)=>go(text,{}),scroll:()=>{},room:()=>0};
/* what is sent for a message with the question marked above the box. A command goes as it is, and the mark stays */
const questionWraps=text=>!/^\/[a-z][\w:-]*(\s|$)/i.test(text);
const questionAbout=(ask,text)=>QUESTION_ABOUT+ask.question+QUESTION_NOT+text;
const questionIsAbout=text=>String(text||'').startsWith(QUESTION_ABOUT)&&text.includes(QUESTION_NOT);
/* the marks a reload kept, as drafts are: [[chat, its question]] */
function questionMarks(text){
  let l;try{l=JSON.parse(text||'[]')}catch(e){return[]}
  return Array.isArray(l)?l.filter(x=>Array.isArray(x)&&/^c\d+$/.test(x[0])&&x[1]&&typeof x[1].id==='string'&&typeof x[1].question==='string'&&Array.isArray(x[1].options)):[];
}
/* F582: a question's option buttons `btns`, drawn as every concept question is (conceptQuestionHTML, 140-plan.js): its
   options page framed above them, or linked */
const questionOptionsHTML=(ask,btns)=>{
  const c=questionConceptItem(ask), frame=ask.frame||(c&&c.frame)||'';  // B957: a concept's page framed as its Needs you card has it
  return(ask.page||frame)&&typeof conceptQuestionHTML==='function'?conceptQuestionHTML({id:'q-'+ask.id,frame,url:(!ask.frame&&c&&c.url)||questionPageURL(ask.page),link:1,title:ask.question},btns):(/^https?:\/\//.test(ask.link||'')?`<a class="asklink qlink" href="${esc(ask.link)}" target="_blank" rel="noopener">Open the link ${typeof I!=='undefined'?I.ext:''}</a>`:'')+btns};  // its own frame id, so it never shares the Needs you card's; B1041: a plain web link stays a plain link
/* B1182: a question's page as a link: a run-page path '/concept/K55' becomes this run page's own concept address, in full */
const questionPageURL=p=>{
  const m=/^\/?concept\/(K\d+[a-z0-9]*)$/.exec(p||'');if(!m)return p||'';
  const r=typeof tq==='function'?tq('concept/'+m[1]):'concept/'+m[1];
  try{return new URL(r,location.href).href}catch(e){return r}};
/* B957: the Needs you concept item a chat question is about: its concept (ask.concept), its item (ask.need), or a K id the
   question names, when that item has its page framed */
function questionConceptItem(ask){
  const ns=(typeof S!=='undefined'&&S.snap&&S.snap.needs)||[], ids=[ask.concept,ask.need,...(String(ask.question||'').match(/\bK\d+[a-z0-9]*\b/g)||[])].filter(Boolean);
  return ns.find(x=>ids.includes(x.id)&&x.frame)||null;
}
const questionChatHTML=ask=>`<button type="button" class="btn qchat" data-qchat="${esc(ask.id)}">Chat about this</button>`;
/* the question, marked above the box: B854a: as the minimized line, so the chat above it shows */
const questionMarkHTML=(n,ask)=>`<div class="card qcard qmin qabout" role="group" aria-label="Chat about this question, not your answer" data-k="question:${esc(n)}" data-v="about:${esc(ask.id)}"><div class="row"><span class="grow ell" title="Chat about this, not your answer">${esc(ask.question)}</span><button type="button" class="icon" data-qunchat="${esc(n)}" aria-label="Back to the question" title="Back to the question">✕</button></div></div>`;
/* F633: one decision card everywhere. An option row (letter, short name, one grey line, ★ on the recommended one) and the
   one main button "Go with B", drawn the same in a chat's question card and under Needs you (conceptPickHTML, 070-plan.js).
   attr: the data attribute a tap on the row sets (data-optsel there, data-qsel here), id: whose rows */
const optLetterAt=j=>typeof optLetter==='function'?optLetter(j):String.fromCharCode(65+j%26);
/* B1209: the letter an option's own words give it ('B. Loop', 'Option C: Dot', a bare 'B'), as its concept page labels
   it; the positional letter only when it gives none */
const optLabelAt=(name,j)=>{const m=/^\s*(?:[Oo]ption\s+)?([A-Z]{1,2})(?:\s*[·:.)\-–—]\s*\S|\s*(?:\(recommended\))?\s*$)/.exec(String(name||''));return m?m[1]:optLetterAt(j)};
const optRowHTML=(attr,id,j,r,sel)=>`<button type="button" class="optrow${j===sel?' on':''}${r.rec?' rec':''}" ${attr}="${id}" data-o="${j}" aria-pressed="${j===sel}"><b class="olt">${r.lt||optLetterAt(j)}</b><span class="grow">${r.name?`<span class="ell oname">${esc(r.name)}</span>`:''}${r.line?`<span class="small ell">${esc(r.line)}</span>`:''}</span>${r.rec?'<span class="ostar" aria-label="recommended">★</span>':''}</button>`;
/* a chat question's own options as those rows: a tap selects (QN.sel, 095-question.js), Go with X answers (data-qpick) */
const questionSel=new Map();
function questionRowsHTML(ask){
  const os=ask.options||[], rec=os.findIndex(o=>o.rec), got=questionSel.get(ask.id), sel=got!=null&&got<os.length?got:rec>=0?rec:0, id=esc(ask.id);
  const short=s=>typeof optShort==='function'?optShort(s):String(s||'').replace(/^\s*(?:[Oo]ption\s+)?[A-Z]{1,2}\s*[·:.)\-–—]\s*(?=\S)/,'');
  const rows=os.map((o,j)=>{const nm=short(o.name), lt=optLabelAt(o.name,j), k=questionTasks(ask,o);return {lt,name:nm.toUpperCase()===lt?'':nm,line:k?`queues ${questionTasksSay(k)}`:'',rec:!!o.rec}});
  const go=(rows[sel]||{}).lt||optLetterAt(sel);
  return `<div class="optrows" role="group" aria-label="Its options">${rows.map((r,j)=>optRowHTML('data-qsel',id,j,r,sel)).join('')}</div><div class="btns optgo"><button type="button" class="btn pri" data-qpick="${sel}" data-q="${id}" aria-label="Go with ${go}: ${esc(questionLabel(os[sel],ask))}">Go with ${go}</button></div>`;
}
/* the Needs you item of a chat question's concept (ask.concept) or the item it is (ask.need), when it is a concept with options: its own card body (page strip,
   lettered rows, Go with X, Later, Chat and ⋯), so the chat and the queue show it alike */
function questionNeedItem(ask){
  const id=ask.concept||ask.need;  // a concept's item has the concept's id (conceptNeedCard)
  if(!id||typeof conceptPickHTML!=='function'||!S.snap)return null;
  const ns=S.snap.needs||[], i=ns.findIndex(x=>x.id===id), n=ns[i];
  return n&&n.label==='CONCEPT'&&(n.acts||[]).some(k=>typeof isAnswer==='function'&&isAnswer(k))?{n,i}:null;
}
function questionCardBody(ask){
  const it=questionNeedItem(ask);
  if(it)return conceptQuestionHTML(it.n,conceptPickHTML(it.n,it.i));
  return questionOptionsHTML(ask,questionRowsHTML(ask));
}
