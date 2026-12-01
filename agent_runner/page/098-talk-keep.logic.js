/* B962: Talk keeps one mic stream open while it shows, for the browser's recognition (Recorded keeps its own): with it the
   iPhone does not ask for the mic again after a reply is cut off, and the sound stays play-and-record for the whole talk */
const talkMicKeep=(shown,way,hasRecognition,canAsk)=>!!shown&&way!=='recorded'&&!!hasRecognition&&!!canAsk;
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{talkMicKeep});
