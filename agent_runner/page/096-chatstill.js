/* B1021: an old chat opens still. Its task card comes from /live, which answers after the first paint, and it minimized
   itself TASK_CARD_AUTO later: two shifts of the dock, and of the session over it. So this browser keeps, per chat, the
   tasks its card last showed and whether it had minimized itself (the latest 100): opened again, the card is drawn from
   the first paint with those, as it was left, and /live changes it only when its tasks did. */
const TWAS_KEY='ar-twas'+(HKEY?':'+HKEY:'');
const chatTaskWasOf=()=>{try{const o=JSON.parse(store.get(TWAS_KEY)||'{}');return o&&typeof o==='object'&&!Array.isArray(o)?o:{}}catch(e){return{}}};
function chatTaskWasSet(n,x){
  const o=chatTaskWasOf(), was=o[n]||{}, now={about:x.about!==undefined?x.about:was.about||[],shown:x.shown!==undefined?x.shown:!!was.shown};
  if(JSON.stringify(was)===JSON.stringify(now))return;
  delete o[n];o[n]=now;store.set(TWAS_KEY,JSON.stringify(Object.fromEntries(Object.entries(o).slice(-100))));
}
/* /live answered for chat n: what its card shows is kept */
function chatTaskKeep(n,live){if(n&&live&&Array.isArray(live.about)){const w=chatTaskWasOf()[n];chatTaskWasSet(n,w&&JSON.stringify(w.about)!==JSON.stringify(live.about)?{about:live.about,shown:false}:{about:live.about})}}  // new tasks show whole first (F584a)
/* what the card of chat n is drawn from: /live's answer, else what was kept of it */
function chatTaskLive(n){
  if(FD.n!==n)return null;if(FD.live)return FD.live;
  const w=chatTaskWasOf()[n];if(w&&Array.isArray(w.about))return{about:w.about};
  const r=((S.snap||{}).sessions||[]).find(x=>x.name===n);return r&&Array.isArray(r.about)?{about:r.about}:null;  // B1037: never opened here: the snapshot's
}
/* the card had minimized itself already: it comes back minimized, with no timer */
const chatTaskShown=n=>!!(chatTaskWasOf()[n]||{}).shown;
