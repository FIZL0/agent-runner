/* The lab's settings (063-lab-settings.logic.js), kept in this browser; nothing real is read or changed */
const LABSET_KEY='ar-lab-settings';
const labKept=()=>labParse(store.get(LABSET_KEY));
function labSave(changes){
  const r=labSaved(labKept(),changes);
  store.set(LABSET_KEY,Object.keys(r.kept).length?JSON.stringify(r.kept):'');
  fetch(tq('snapshot')).then(x=>x.json()).then(takeSnap).catch(()=>{});  // the example, drawn with them
  return r.answer;
}
