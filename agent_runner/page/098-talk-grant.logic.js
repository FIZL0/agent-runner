/* B888: on iPhone Safari a mic allowed afresh (the browser asked again and the person tapped Allow), or a listen
   that ended with no words, can leave the audio session as it was set up during the ask: the next recognizer starts
   and hears nothing. Then the next listen sets the audio session up again before its recognizer starts.
   was, now: the mic permission before and after a change ('' when the browser cannot say); words: the listen's words,
   tries: how many recognizers it started (null when no listen ended) */
function micAfresh(was,now,words,tries){
  if(now==='granted'&&!!was&&was!=='granted')return true;
  return tries!=null&&tries>0&&!String(words||'').trim();
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{micAfresh});
/* B961: on iPhone Safari a mic started right after page playback can show the allow-access prompt again: audiostart
   then comes long after start, and the recognizer often hears nothing. A listen like that, with no words, is started
   once more with the audio session set up afresh. MIC_ASKED ms between start and audiostart mean a prompt */
const MIC_ASKED=900;
function micAskedAgain(startAt,audioAt){return !!startAt&&!!audioAt&&audioAt-startAt>=MIC_ASKED}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{micAskedAgain});
