/* B1233: the words in the session's input are a message the chat already sent (the agent CLI puts a prompt back in its
   input when it is stopped before it answered it): seen in a control chat whose 'done' came back there, which made the
   page show the whole terminal. text: the input's words (feedFoot's text); entries: the chat's feed */
const putBackWords=t=>String(t||'').replace(/\s+/g,' ').trim();
function feedPutBack(text,entries){
  const t=putBackWords(text);if(!t)return false;
  return(entries||[]).filter(e=>e&&e.kind==='you').slice(-3).some(e=>putBackWords(e.text)===t);
}
/* does the session's whole screen show (its prompt and the lines under it), not the chat view? Only when its prompt is not
   found, holds a shell command, or holds words the person typed into it there; put-back words keep the chat view, and
   the page shows them as a message not sent (feedPutBackHTML) */
const feedAll=(foot,entries)=>!foot||!!foot.bash||!!foot.text&&!feedPutBack(foot.text,entries);
/* the put-back words as a bubble, with Send (Enter in the session) */
function feedPutBackHTML(foot,entries){
  if(!foot||foot.bash||!foot.text||!feedPutBack(foot.text,entries))return'';
  const e=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  return`<div class="u pending putback">${e(foot.text)}<div class="small">Not sent: the session was stopped before it answered, so this is back in its input</div><div class="btns"><button type="button" class="btn pri" data-feedkey="enter">Send again</button></div></div>`;
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{feedPutBack,feedAll,feedPutBackHTML});
