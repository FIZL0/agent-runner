/* F523, F636: the mic note: what keeps the mic from listening, as a short line by the mic ({key,head,text}; null when it
   listens or is at rest). key: its cause, so each cause shows once. why: micProblem; perm: the mic permission ('prompt',
   'granted', 'denied', '' unknown); listening: a listen is under way, on: its mic takes sound; note: the talk line after
   a listen that heard nothing */
function micAlert(why,perm,listening,on,note){
  const type='Or type instead.';
  if(why)return {key:'why:'+why,head:'The mic cannot listen here',text:why};
  if(perm==='denied')return {key:'denied',head:'The mic is not allowed',text:`Allow it in the browser's settings, then reload. ${type}`};
  if(listening&&!on)return perm==='prompt'?{key:'allow',head:'Allow the mic',text:'Tap Allow when the browser asks.'}:{key:'starting',head:'Starting the mic…',text:'Tap Allow if the browser asks.'};
  if(listening)return null;
  const n=String(note||'');
  if(/no sound reached it/.test(n))return {key:'nosound',head:'No sound reaches the mic',text:type};
  if(/cut off|error:/.test(n))return {key:'error',head:'The mic stopped with an error',text:`If it keeps happening, reload. ${type}`};
  if(/^Heard nothing/.test(n))return {key:'nospeech',head:'No speech was heard',text:'Tap the mic and speak again.'};
  return null;
}
/* F636: the note shows once per cause: a cause already shown (seen: its keys) stays quiet until a new cause comes */
const micNoteShows=(a,seen)=>!!a&&!(seen||[]).includes(a.key);
const MIC_NOTE_MS=5000;  // F636: a note goes after this long, or on a tap
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{micAlert,micNoteShows,MIC_NOTE_MS});
