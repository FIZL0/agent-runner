/* B1049: what the digest card says, from the items Needs you shows now (`needs`), not the count the snapshot was
   taken with: none shown, or none of them with a recommended answer, and there is no card (a Close-only card over an
   empty list said "1 item" beside "Nothing needs you."). The run's line stays when its count still holds. */
function digestShown(d,needs){
  if(!d)return null;
  const ids=new Set((needs||[]).map(n=>n.id)), n=ids.size;
  const recs=(d.recs||[]).filter(r=>ids.has(r.id));
  if(!n||!recs.length)return null;
  const s=(k,w)=>`${k} ${w}${k===1?'':'s'}`;
  const line=d.count===n&&(d.recs||[]).length===recs.length?d.line:`Needs you: ${s(n,'item')}. ${s(recs.length,'item')} ${recs.length===1?'has':'have'} a recommended answer.${d.review?` ${s(d.review,'change')} to review.`:''}`;  // F733d
  return{...d,count:n,recs,line};
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{digestShown});
