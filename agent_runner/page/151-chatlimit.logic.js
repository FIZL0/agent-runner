/* B900: a terminal chat whose Claude session hit its usage limit ('Usage limit reached · Continuing automatically at 4am')
   takes no reply until it resumes: its screen's last lines tell, and the reply box gives way to a line saying when */
function chatLimit(screen){
  const lines=String(screen||'').split('\n').map(l=>l.trim()).filter(Boolean).slice(-12);
  for(let i=lines.length-1;i>=0;i--){
    const l=lines[i];
    if(/^●/.test(l))return null;  // the agent wrote after it: an old limit, it has resumed
    if(!/usage limit reached|(5-hour|session|weekly|opus) limit reached|limit reached.*resets/i.test(l))continue;
    const m=l.match(/(?:continuing automatically at|resets(?: at)?|resumes(?: at)?)\s+([^·|()]+?)\s*(?:[·|(]|$)/i);
    return {line:m?`Usage limit reached: it resumes at ${m[1]}`:'Usage limit reached: it resumes by itself later'};
  }
  return null;
}
/* the dock's box, or the limit's line in its place */
function chatLimitDock(screen,boxHTML){
  const l=chatLimit(screen);
  return l?`<div class="limitline" role="status">${l.line.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c])}</div>`:boxHTML;
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{chatLimit,chatLimitDock});
