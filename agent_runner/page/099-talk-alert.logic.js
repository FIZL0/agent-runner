/* F523: the mic alert: what keeps the mic from listening, as a large centred message ({head,text}; null when it listens
   or is at rest). why: micProblem; perm: the mic permission ('prompt', 'granted', 'denied', '' unknown); listening: a
   listen is under way, on: its mic takes sound; note: the talk line after a listen that heard nothing */
function micAlert(why,perm,listening,on,note){
  const type='Or type your message instead.';
  if(why)return {head:'The mic cannot listen here',text:why};
  if(perm==='denied')return {head:'The mic is not allowed',text:`Allow the mic for this site in the browser's settings, then reload the page. ${type}`};
  if(listening&&!on)return perm==='prompt'?{head:'Allow the mic',text:`Tap Allow when the browser asks, then speak once it says Listening. ${type}`}:{head:'Starting the mic…',text:'Tap Allow if the browser asks, then speak once it says Listening.'};
  if(listening)return null;
  const n=String(note||'');
  if(/no sound reached it/.test(n))return {head:'No sound reaches the mic',text:n};
  if(/cut off|error:/.test(n))return {head:'The mic stopped with an error',text:`${n} If it keeps happening, reload the page. ${type}`};
  if(/^Heard nothing/.test(n))return {head:'No speech was heard',text:`Tap the mic and speak again. ${type}`};
  return null;
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{micAlert});
