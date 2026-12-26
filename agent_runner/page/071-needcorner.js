/* F840b: a Needs you card's corner icons, top right: Later (a clock: it shelves the item) and Runner decides (the
   agent-runner mark: the agent goes with its recommended option). They are no buttons in the card's rows; each has
   its tooltip and aria-label, and no words of its own */
const NEED_CORNER={need_runner:['runner','Runner decides: the agent goes with its recommended option'],need_later:['clock','Later: set it aside until you bring it back']};
/* the agent-runner mark, as the favicon draws it (until the icon concept R52 picks one) */
const RUNNER_ICON=ic('<circle cx="12" cy="12" r="8" stroke-width="2.6" stroke-dasharray="40 10" transform="rotate(-70 12 12)"/><circle cx="12" cy="12" r="2.6" fill="currentColor" stroke="none"/>');
const needCorner=k=>!!NEED_CORNER[k];
function needCornerHTML(n){
  const ks=Object.keys(NEED_CORNER).filter(k=>(n.acts||[]).includes(k)&&controlOf(k));
  if(!ks.length)return '';
  return `<div class="needcorner" role="group" aria-label="Set it aside or let the runner decide">${ks.map(k=>{const [i,t]=NEED_CORNER[k];
    return `<button class="icon${ctlBusy(k,n.id)?' busy':''}" data-ctl="${esc(k)}" data-tid="${esc(n.id)}" aria-label="${esc(t)}" title="${esc(t)}">${i==='runner'?RUNNER_ICON:I[i]||''}</button>`}).join('')}</div>`;
}
