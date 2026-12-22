/* F806: a parked merge's attempts, one short line each, their full paths behind a details fold */
function needTries(xs){xs=xs||[];
  return xs.length?`<ul class="tries">${xs.map(t=>`<li>${E_(t.line)}<details class="trypaths"><summary>Details</summary><code>${E_(t.wip)}</code>${(t.paths||[]).map(p=>`<code>${E_(p)}</code>`).join('')}</details></li>`).join('')}</ul>`:''}
/* F806: the notes of items folded into this one ('Also waits on this: …'): a heading, body text, 2 lines with a show more */
const WAITS_ON=/^Also waits on this:\s*/;
function needWaitsOn(notes){const xs=(notes||[]).filter(x=>WAITS_ON.test(x));
  return xs.length?`<section class="waitson"><h3>Also waits on this</h3>${xs.map(x=>{const t=x.replace(WAITS_ON,'');return t.length>140?`<details class="waitmore"><summary><span class="clamp2">${askWords(t)}</span><span class="more">Show more</span></summary></details>`:`<p class="waitmore">${askWords(t)}</p>`}).join('')}</section>`:''}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{needTries,needWaitsOn});
/* F831: what the Needs-you review closed or reworded, each with its reason, folded under Needs you */
function needFilteredFold(xs){xs=xs||((typeof S!=='undefined'&&S.snap)||{}).need_filtered||[];
  return xs.length?`<details class="needfiltered" data-k="needfiltered"><summary>Filtered by the review · ${xs.length}</summary><ul>${xs.map(x=>`<li><b>${E_(x.what)}</b> ${E_(x.before||x.id)}${x.after?`<div class="small">Now: ${E_(x.after)}</div>`:''}<div class="small">${E_(x.reason)}</div></li>`).join('')}</ul></details>`:''}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{needFilteredFold});
