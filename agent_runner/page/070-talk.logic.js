/* why the mic cannot listen here ('' when it can): Chrome gives the mic only to https or localhost; B130: Safari
   hides speech recognition outside a secure context, so plain http is checked first */
function micProblem(secure,hasRecognition){
  if(!secure)return 'The mic needs https or localhost, and this address is plain http: open the https link (run status prints it when Tailscale Serve gives one). Type below instead.';
  if(!hasRecognition)return 'This browser cannot turn speech into text (Chrome, Edge and Safari can). Type below instead.';
  return '';
}
/* F115: dictation in the message box: why its mic cannot listen ('' when it can), as micProblem says for Talk */
const dictProblem=(secure,hasRecognition)=>micProblem(secure,hasRecognition).replace('Type below instead.','Type your message instead.');
/* the mic button beside attach: `why` (dictProblem) keeps it tappable, to say why; `on` while it listens */
function dictButton(why,on,icon){
  const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const label=why||(on?'Stop dictating':'Dictate: your words go into the box to edit');
  return `<button type="button" class="tool dict${on?' on':''}${why?' off':''}" data-dict aria-pressed="${!!on}" aria-label="${e(label)}" title="${e(label)}">${icon||''}</button>`;
}
/* the box's words while dictating: what it held when the mic started, then the words heard */
function dictInsert(draft,words){
  const d=String(draft||''), w=String(words||'').trim();
  if(!w)return d;
  return d.trim()?d.replace(/\s+$/,'')+' '+w:w;
}
/* B132: the talk line after a listen that ended with no words, naming the last error the recognizer gave */
/* B162: with how the mic was started (tap, hold, auto) and how long it ran before the error; a mic cut off
   ('aborted') gets what to try, in plain words, unless the person stopped it */
/* B804b: early: a hold let go while Recorded's mic was opening, or just after it opened */
function heardNothing(err,mode,ms,tries,stopped,on,msg,early){
  const d=(msg?': '+msg:'')+[mode||'',ms==null?'':`after ${(ms/1000).toFixed(1)} s`,tries>1?`${tries} tries`:''].filter(Boolean).map(x=>', '+x).join('');
  if(!err){const x=d?` (${d.slice(2)})`:'';return early?`${MIC_STARTING}.${x}`:stopped&&on===false?`${MIC_EARLY}.${x}`:`Heard nothing${x}`}
  if(err==='aborted'&&!stopped)return `The mic was cut off before it heard anything. Stop any other app that uses sound or the mic, then try again. (${err}${d})`;
  if(err==='aborted')return `${on===false?MIC_EARLY:MIC_NO_SOUND}. (${err}${d})`;
  return `Heard nothing (error: ${err}${d})`;
}
const MIC_EARLY='The mic was stopped before it was on. Allow it if the browser asks, wait until this line says Listening…, then speak';
/* B162b1a: the person's mic reports (iPhone, earbuds on and off) show the mic on and no sound reaching the recognizer at
   all, so the line says what to do now: type, and run the Mic test, whose report shows which condition hears */
const MIC_NO_SOUND='The mic was on, but no sound reached it. Type your message instead, or open Talk settings, run Mic test… and copy its report';
const MIC_STARTING='The mic was still starting. Allow it if the browser asks, hold until this line says Listening…, then speak';
/* B804b: Recorded's mic is opened afresh in the listen, as no sound came; before the first opening the listen is not on yet */
const micOpening=rec=>!!rec&&!!rec.recorded&&rec.on===false;
const MIC_EARLY_MS=500;
/* a hold let go before Recorded's mic took sound, or within MIC_EARLY_MS of it where the press found it not open */
const micEarly=(t,rec,by)=>t.mode==='hold'&&/^(pointerup|touchend)$/.test(by)&&!!rec&&!!rec.recorded&&(micOpening(rec)||!t.on||(t.late&&t.stopAt-t.onAt<MIC_EARLY_MS));
/* B162: the mic report: what happened from the press on the mic to its end, each with its ms. WebKit's 'aborted' is
   any failure of the system's recognizer (silence too), and only the error's message tells them apart; a stop before
   its start gives an end with no error. Words heard are counted, not kept. B216: a run of growing results is one line,
   the newest; must: the line goes in a full report too */
function micLog(what,fresh,own,must){
  if(!own&&(fresh||!TK.trail))TK.trail={at:Date.now(),ev:[],more:0,past:micPast()};
  const t=own||TK.trail;
  const ev=`${Date.now()-t.at} ms ${what}`, grows=/ ms result, \d+ letters(, \d+ final)?$/;
  if(grows.test(ev)&&grows.test(t.ev[t.ev.length-1]||''))t.ev[t.ev.length-1]=ev;
  else if(must||t.ev.length<120)t.ev.push(ev);else t.more++;
}
/* B178: what the sound is for, where the browser lets a page say (iOS): 'play-and-record' for the mic, which puts
   Bluetooth earbuds in the hands-free profile, 'playback' once no mic is on (F161c: Recorded's open one too) or about to be */
function soundAs(type){
  try{const a=navigator.audioSession;
    /* B888: after a fresh Allow or a listen with no words, the mic's session is set up again: auto, then play-and-record */
    if(a&&type==='play-and-record'&&TK.afresh){TK.afresh=false;if(a.type===type)a.type='auto';a.type=type;micLog(`audio session set up again: ${type}, ${a.state||''}`);return}
    if(!a||a.type===type||(type==='playback'&&(MIC.rec||MIC.next||TK.ear||(REC.open&&!REC.open.rest)||(typeof TALKMIC!=='undefined'&&TALKMIC.stream))))return;  // B962: Talk's kept mic
    a.type=type;micLog(`audio session ${type}, ${a.state||''}`)}catch(e){}
}
