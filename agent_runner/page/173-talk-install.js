/* --- F521: Talk settings install the computer's voice (Kokoro) or Recorded mode (Whisper) on the run's machine
   (POST /speech/install), then poll its progress; once done, the voices or the engine are read again -------------------- */
const INST={};  // engine: {running, done, error, lines}
function instPoll(eng){
  fetch(tq('speech/install?engine='+eng)).then(r=>r.json()).then(j=>{
    INST[eng]=j;
    if(j.running)setTimeout(()=>instPoll(eng),2000);
    else if(j.done){
      if(eng==='kokoro'){loadVoices();talkSet('voice','');toast("The computer's voice is installed: replies use it from the next one")}
      else{REC.engine=null;REC.asked=false;talkSet('way','recorded');toast('Recorded mode is installed and on')}
    }
    render(true);
  }).catch(()=>setTimeout(()=>instPoll(eng),4000));
}
function instStart(eng){
  INST[eng]={running:true,lines:[],error:''};render(true);
  fetch(tq('speech/install'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({engine:eng})})
    .then(r=>r.json()).then(j=>{INST[eng]=j;if(!j.ok)INST[eng].error=j.out||'The install did not start';else instPoll(eng);render(true)})
    .catch(()=>{INST[eng]={error:'No connection to the run'};render(true)});
}
/* the button, or its progress, in Talk settings; label: what the button says */
function instRow(eng,label){
  if(HOME_PAGE)return '';
  const s=INST[eng]||{};
  if(s.running)return `<div class="small">Installing… ${esc((s.lines||[]).slice(-1)[0]||'')}</div>`;
  return `${s.error?`<div class="small">The install failed: ${esc(s.error)}</div>`:''}<div class="btns"><button class="btn" data-install="${eng}">${esc(s.error?'Try again':label)}</button></div>`;
}
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-install]');if(b)instStart(b.dataset.install)});
