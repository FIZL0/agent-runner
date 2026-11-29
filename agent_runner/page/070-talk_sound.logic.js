/* B166: a run voice reads, or may once the run has said which it has */
const audioWanted=()=>!!(AU.got?runVoice(AU.got,TS.voice):TS.voice!=='system');
/* B166: in the press that starts the mic, after rec.start() (or the stop of the recognizer it waits for): the audio elements load the silent clip and play nothing, for
   Safari lets one play later whose load() a tap called. So a listen that ends with no second tap has had its tap too */
function audioReady(){
  if(AU.ok||!audioWanted())return;
  try{audioSrc(new Blob([silentWav()],{type:'audio/wav'})).load();holdEl().load()}catch(e){}
}
/* B166: a press again while the silent clip of the last one still plays: it stops before the mic starts (B132) */
const unlockEnd=()=>{for(const a of [AU.el,AU.hold])if(a&&!a.paused)a.pause()};
/* B174: a reply is read now, by itself or by its play button; and what Talk's state is once nothing is read */
const talkReads=()=>TK.state==='speaking'||!!TK.playing, talkRest=()=>TK.wait?'thinking':'';
/* B174: the replies that landed while the mic was on (or another was read), played in order once it has ended */
function talkNext(){
  if(!TK.later||!TK.later.length)return;
  if(!TS.read){TK.later=[];return}
  if(!(TK.ear||TK.hold||MIC.rec||MIC.next||TK.held||talkReads()))speak(TK.later.shift());
}
/* B174: iOS can skip a sound's last event, so a look each second while a reply is read ends one that makes no sound.
   w: turn, the reply's TK.turn; own, the browser's voice reads; clip, the element that plays a clip; at, the last sign
   of sound, and len, the letters the browser's voice is at; begun, heard at all; hid, the page was hidden; end(e) */
const SOUND_LOOK=1000, SOUND_LIMIT=10000;
const SPEECH_NONE='No sound came. Tap play on the reply, and check the silent switch and the volume';  // B166a
function soundWatch(w){TK.watch=w;setTimeout(()=>soundCheck(w,true),SOUND_LOOK)}
function soundCheck(w,more){
  if(TK.watch!==w||TK.turn!==w.turn||!talkReads())return;
  if(more)setTimeout(()=>soundCheck(w,true),SOUND_LOOK);
  const ss=window.speechSynthesis, a=w.clip, late=Date.now()-w.at>SOUND_LIMIT+(w.own&&ss.speaking?200*w.len:0);
  if(w.own){
    const quiet=ss.paused||!(ss.speaking||ss.pending);
    w.quiet=quiet?w.quiet+1:0;
    if(!late&&w.quiet<(w.begun?2:4))return;
    if(TK.trail)micLog(`sound: the browser's own voice ${w.begun?'ended, with no event':'never started'}`);
    const ok=quiet&&w.begun&&!w.hid&&!ss.paused;  // read to its end: auto listen may follow, so no speechSynthesis call (B132)
    if(!ok)ss.cancel();
    if(!w.begun&&!w.hid)TK.note=SPEECH_NONE;  // B166a: the voice never started: said in words, with what to do
    w.end(ok?null:{type:'error'});
  }else if(a){
    if(a.ended){if(a.onended)a.onended()}
    else if(a.error){if(a.onerror)a.onerror()}
    else if(a.paused){if(++w.quiet>1){if(TK.trail)micLog('sound: the clip stays paused');hush(true)}}
    else if(a.currentTime!==w.spot){w.spot=a.currentTime;w.at=Date.now();w.quiet=0}
    else if(late){if(TK.trail)micLog('sound: the clip stands still');hush(true)}
  }
}
/* the page was hidden, or shows again: look at once, with 3 s left for a sound that goes on */
function soundSeen(hidden){
  const w=TK.watch;if(!w)return;
  if(hidden){w.hid=true;return}
  w.at=Math.max(w.at,Date.now()-SOUND_LIMIT+3000);soundCheck(w);
}
/* B178: an error in plain words: a fetch with no answer is 'Load failed' in Safari, 'Failed to fetch' elsewhere */
const plainErr=e=>e&&((e.name==='TypeError'&&/load failed|fetch|network|connection|offline|cancelled|hostname|timed out/i.test(e.message))||e.name==='NetworkError'||e.name==='AbortError')?'no connection':e&&e.name==='SyntaxError'?'its answer made no sense':String((e&&e.message)||e);
const micReport=(t,head)=>[...head,...t.ev,...(t.more?[`and ${t.more} more`]:[])].join('\n');
/* a Talk message as the person said it: without the first message's brief or a later one's reminder */
const talkShown=t=>{t=String(t||'');const i=t.indexOf('\n\nThey said: ');
  return (/^Talk mode:/.test(t)&&i>=0?t.slice(i+13):t.replace(/^\(Talk: [^)]*\) /,'')).trim()};
/* the reply to read aloud: the session's words after `mark` (feedMark at the send; a number is an index), once its
   last entry is its words ('' while it still works or has said nothing new). said: the person's words, for a send
   with no mark */
function talkReply(entries,mark,said){
  const es=feedAfter(entries,mark===undefined?0:mark,said);
  if(!es.length||es[es.length-1].kind!=='say')return '';
  return es.filter(e=>e.kind==='say').map(e=>plain(e.text)).join(' ').trim();
}
