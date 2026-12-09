/* B1045: an ended chat that is opened comes back at once (its transcript is kept): whether to resume chat n now, from
   its /terminal answer `info` and the chats already tried this time it was opened (`tried`: the Resume card shows then) */
function chatAutoResume(n,info,tried){
  return /^c\d+$/.test(String(n||''))&&!!info&&!info.ok&&!!info.resume&&!(tried||[]).includes(n);
}
/* B1045: the chat a page reports as open to the run (a chat cN; '' for a slot, a new chat or none) */
const chatFocusOf=n=>/^c\d+$/.test(String(n||''))?n:'';
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{chatAutoResume,chatFocusOf});
