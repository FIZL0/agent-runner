const micWhy=()=>micProblem(window.isSecureContext!==false,!!SR||talkRec());
/* F115: dictation into the message box: DK.rec the recognizer while it listens, DK.key the box it fills, DK.base
   what that box held when it started. The words go into the box to edit; nothing is sent. */
const DK={rec:null,key:'',base:''};
const dictWhy=()=>dictProblem(window.isSecureContext!==false,!!SR);
/* B162: one recognizer at a time (iOS allows one, and aborts the second): MIC.rec is the one under way or still
   ending, MIC.next the start that waits for its end. One whose end never comes is aborted after MIC_WAIT ms. */
const MIC={rec:null,next:null,timer:0}, MIC_WAIT=1500, MIC_RETRY=250, MIC_END=5000, MIC_PAUSE=2000, MIC_GAP=1000, MIC_DEAF=3000;
function micWhenFree(start,cancel){
  if(MIC.next&&MIC.next.cancel)MIC.next.cancel();
  MIC.next=null;clearTimeout(MIC.timer);
  const old=MIC.rec;if(!old)return start();
  MIC.next={start,cancel};
  /* the abort's own onend starts the next; with none after as long again, the old one is taken for gone */
  const gone=()=>{if(MIC.rec!==old)return;if(TK.trail)micLog('the old one is taken for gone');const end=old.onend;old.onresult=old.onerror=old.onend=null;if(end)end()};
  MIC.timer=setTimeout(()=>{if(MIC.rec!==old)return;MIC.timer=setTimeout(gone,MIC_WAIT);if(TK.trail)micLog('abort of the old one');try{old.abort()}catch(e){}},MIC_WAIT);
  if(TK.trail)micLog('stop by the next start');
  try{old.stop()}catch(e){}
}
/* B162b1a1: a reply's clips cut off by a press: iOS keeps the page's playback session, and a mic started then hears
   nothing. Both elements are paused and emptied, the media session let go, and then() runs once the clip element
   says it is emptied (at most CLIP_WAIT ms), CLIP_SETTLE ms later */
const CLIP_WAIT=600, CLIP_SETTLE=300;
function audioRelease(then){
  const a=AU.el;let done=false;
  const go=()=>{if(done)return;done=true;if(a)a.onemptied=null;setTimeout(then,CLIP_SETTLE)};
  if(AU.hold){try{AU.hold.pause()}catch(e){}}
  try{const m=navigator.mediaSession;if(m){m.playbackState='none';m.metadata=null}}catch(e){}
  if(!a||!a.getAttribute||!a.getAttribute('src'))return go();
  a.onended=a.onerror=a.onpause=null;a.onemptied=go;
  try{if(!a.paused)a.pause();a.removeAttribute('src');a.load()}catch(e){}
  if(AU.url){try{URL.revokeObjectURL(AU.url)}catch(e){}AU.url=''}
  setTimeout(go,CLIP_WAIT);
}
function micFree(rec){
  if(MIC.rec!==rec)return;
  const n=MIC.next;MIC.rec=MIC.next=null;clearTimeout(MIC.timer);if(n)n.start();else talkNext();
}
function dictShow(words){
  const v=dictInsert(DK.base,words);store.set(DRAFT_KEY(DK.key),v);
  const ta=document.querySelector('[data-in]');if(ta&&boxKey()===DK.key){ta.value=v;grow(ta)}
}
function dictate(){
  const why=dictWhy();if(why)return toast(why,true);
  if(DK.rec){if(MIC.rec===DK.rec)DK.rec.stop();else{MIC.next=null;DK.rec=null;render(true)}return}  // B162: or it still waits for its turn
  if(TK.state==='listening')return toast("Talk's mic is listening: tap it to stop, then dictate.",true);  /* it has the recognizer */
  const ta=document.querySelector('[data-in]');if(!ta)return;
  let rec;try{rec=new SR()}catch(e){return toast(`The mic could not start: ${e.message||e}`,true)}
  DK.rec=rec;DK.put=false;DK.key=boxKey();DK.base=ta.value;
  rec.lang=navigator.language||'en-US';rec.interimResults=true;rec.continuous=false;
  let final='', heard='';
  rec.onresult=e=>{let interim='';final='';for(let i=0;i<e.results.length;i++){const x=e.results[i];if(x.isFinal)final+=x[0].transcript;else interim+=x[0].transcript}  // B217: all of e.results, as hear()
    heard=final+interim;dictShow(heard)};
  rec.onerror=e=>{if(e.error==='not-allowed'||e.error==='service-not-allowed')toast('The browser did not let the page use the mic: allow it in the site settings, or type instead.',true);
    else if(e.error!=='no-speech'&&e.error!=='aborted')toast(`The mic stopped: ${e.error}`,true)};
  rec.onend=()=>{DK.rec=null;dictShow(heard);render(true);
    const t=document.querySelector('[data-in]');if(t&&boxKey()===DK.key&&!DK.put){t.focus({preventScroll:true});t.setSelectionRange(t.value.length,t.value.length)}micFree(rec);soundAs('playback')};
  render(true);
  micWhenFree(()=>{MIC.rec=rec;recFree();soundAs('play-and-record');try{rec.start()}catch(e){DK.rec=null;toast(`The mic could not start: ${e.message||e}`,true);render(true);micFree(rec);soundAs('playback')}},()=>{DK.rec=null});
}
/* F115: a chat's terminal colours are the run app's own tokens */
const TERM={mode:''};
/* B962: Talk's own mic stream (talkMicKeep): asked for once, in the press that opens Talk or presses the mic, and kept
   until Talk is left or hidden; soundAs keeps play-and-record while it is held */
const TALKMIC={stream:null,asking:null,timer:0};
const talkMicShown=()=>!document.hidden&&S.view==='talk'&&!S.thread&&S.sheet!=='mictest';
const talkMicCan=()=>!!(navigator.mediaDevices&&navigator.mediaDevices.getUserMedia);
function talkMicOpen(soon){
  if(!talkMicKeep(soon||talkMicShown(),TS.way,!!SR,talkMicCan())||TALKMIC.asking)return;
  const s=TALKMIC.stream;
  if(s&&s.getAudioTracks().some(t=>t.readyState==='live'))return;
  if(s)talkMicFree();
  soundAs('play-and-record');
  const p=TALKMIC.asking=navigator.mediaDevices.getUserMedia({audio:true}).then(st=>{
    if(TALKMIC.asking===p)TALKMIC.asking=null;
    TALKMIC.stream=st;if(TK.trail)micLog('Talk mic kept open');
    setTimeout(talkMicLook,soon?REC_COMES:0);
  },e=>{if(TALKMIC.asking===p)TALKMIC.asking=null;if(TK.trail)micLog(`Talk mic not kept open: ${(e&&e.name)||e}`)});
}
function talkMicLook(){
  clearTimeout(TALKMIC.timer);
  if(!TALKMIC.stream)return;
  if(!talkMicKeep(talkMicShown(),TS.way,!!SR,true))return talkMicFree();
  TALKMIC.timer=setTimeout(talkMicLook,1000);
}
function talkMicFree(){
  const s=TALKMIC.stream;TALKMIC.stream=null;clearTimeout(TALKMIC.timer);
  if(s)for(const t of s.getTracks())try{t.stop()}catch(e){}
  soundAs('playback');
}
document.addEventListener('pointerdown',e=>{const t=e.target&&e.target.closest;if(!t)return;
  if(e.target.closest('[data-mic]'))talkMicOpen();else if(e.target.closest('[data-view="talk"]'))talkMicOpen(true)},true);
document.addEventListener('visibilitychange',()=>talkMicLook());
