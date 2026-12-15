/* The lab's changes to review (064-lab-review.logic.js), kept in this browser; nothing real is pushed or undone */
const LABREV_KEY='ar-lab-review';
const labReviewKept=()=>labReviewParse(store.get(LABREV_KEY));
const labReviewDraw=()=>fetch(tq('snapshot')).then(x=>x.json()).then(takeSnap).catch(()=>{});
/* the answer to a review's action; null for any other */
function labReviewRan(name,args){
  const r=labReviewDone(labReviewKept(),name,args||{});if(!r)return null;
  if(r.answer.ok&&name!=='pitch_ask'){store.set(LABREV_KEY,JSON.stringify(r.kept));labReviewDraw()}
  return r.answer;
}
const labReviewNote=()=>labSnap(S.snap)?`<div class="small">For this lab only: these changes are examples, and no press pushes or undoes anything.</div>${Object.keys(labReviewKept()).length?'<div class="btns"><button class="btn" data-labrevreset>Put the examples back</button></div>':''}`:'';
document.addEventListener('click',e=>{
  if(!e.target.closest('[data-labrevreset]'))return;
  store.set(LABREV_KEY,'');S.reviewAns={};S.reviewOpen={};S.pitchOpen={};S.sure=null;labReviewDraw();
});
