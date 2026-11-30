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
/* F582: a question about a page of options (a concept's) shows it framed as its Needs you item does (conceptFrame,
   140-plan.js, with Full page); a page with no local copy is a plain link */
const questionPageHTML=ask=>ask&&ask.frame&&typeof conceptFrame==='function'?conceptFrame({id:'q-'+ask.id,frame:ask.frame,url:ask.page,title:ask.question})
  :/^https?:\/\//.test((ask&&ask.page)||'')?`<a class="btn qpage" href="${esc(ask.page)}" rel="noopener">Open the options page</a>`:'';
const questionChatHTML=ask=>questionPageHTML(ask)+`<button type="button" class="btn qchat" data-qchat="${esc(ask.id)}">Chat about this</button>`;
/* the question, marked above the box: B854a: as the minimized line, so the chat above it shows */
const questionMarkHTML=(n,ask)=>`<div class="card qcard qmin qabout" role="group" aria-label="Chat about this question, not your answer" data-k="question:${esc(n)}" data-v="about:${esc(ask.id)}"><div class="row"><span class="grow ell" title="Chat about this, not your answer">${esc(ask.question)}</span><button type="button" class="icon" data-qunchat="${esc(n)}" aria-label="Back to the question" title="Back to the question">✕</button></div></div>`;
