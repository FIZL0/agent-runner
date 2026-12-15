/* F806: a parked merge's attempts, one short line each, their full paths behind a details fold */
function needTries(xs){xs=xs||[];
  return xs.length?`<ul class="tries">${xs.map(t=>`<li>${E_(t.line)}${(t.paths||[]).length?`<details class="trypaths"><summary>Details</summary>${t.paths.map(p=>`<code>${E_(p)}</code>`).join('')}</details>`:''}</li>`).join('')}</ul>`:''}
/* F806: the notes of items folded into this one ('Also waits on this: …'): a heading, body text, 2 lines with a show more */
const WAITS_ON=/^Also waits on this:\s*/;
function needWaitsOn(notes){const xs=(notes||[]).filter(x=>WAITS_ON.test(x));
  return xs.length?`<section class="waitson"><h3>Also waits on this</h3>${xs.map(x=>`<details class="waitmore"><summary><span class="clamp2">${askWords(x.replace(WAITS_ON,''))}</span><span class="more">Show more</span></summary></details>`).join('')}</section>`:''}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{needTries,needWaitsOn});
