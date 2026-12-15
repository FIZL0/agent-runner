/* --- F671: one quiet note under Devices, on the run page and Runner Home: 'View it from anywhere with Tailscale',
   only while GET https-offer says the page has no Tailscale https link (setup never asks).
   B1047b: the note offers one action for the state (Install, Log in, Turn on https), not prose ------------------- */
const HTSO={d:null,loading:false,busy:false,err:''};
async function hoLoad(){
  if(HTSO.loading)return;HTSO.loading=true;
  try{const r=await fetch(tq('https-offer'));HTSO.d=await r.json()}catch(e){HTSO.d={offer:false}}
  HTSO.loading=false;render(true);
}
async function hoOn(){
  HTSO.busy=true;HTSO.err='';render(true);
  let d;try{const r=await fetch(tq('https-offer/on'),{method:'POST'});d=await r.json()}catch(e){d={ok:false,error:String(e)}}
  HTSO.busy=false;
  if(d.ok){toast('https is on');HTSO.d=null;hoLoad()}
  else{HTSO.err=d.error||'Could not turn it on';if(d.cmd&&HTSO.d&&HTSO.d.action)HTSO.d.action.cmd=d.cmd;render(true)}
}
function httpsOfferHTML(){
  if(HTSO.d===null){if(!HTSO.loading)setTimeout(hoLoad,0);return ''}
  if(!HTSO.d.offer)return '';
  const a=HTSO.d.action||{};
  const btn=a.kind==='serve'?`<button data-hoon ${HTSO.busy?'disabled':''}>${HTSO.busy?'Turning on…':esc(a.label)}</button>`
    :a.link?`<a class="btn" href="${esc(a.link)}" target="_blank" rel="noopener">${esc(a.label)}</a>`:'';
  const cmd=a.cmd?`<div class="small"><code>${esc(a.cmd)}</code> <button class="ghost" data-hocopy>Copy</button> ${runBtn(a.cmd)}</div>`:'';
  const err=HTSO.err?`<div class="small err">${esc(HTSO.err)}: run the command instead.</div>`:'';
  return card(`<b>View it from anywhere with Tailscale</b><div class="small">${esc(a.text||'')}</div>${err}<div>${btn}</div>${cmd}`,'','data-k="httpsoffer"');
}
document.addEventListener('click',e=>{
  const q=s=>e.target.closest&&e.target.closest(s);
  if(q('[data-hoon]'))hoOn();
  else if(q('[data-hocopy]'))(navigator.clipboard?navigator.clipboard.writeText(((HTSO.d||{}).action||{}).cmd||''):Promise.reject()).then(()=>toast('Command copied'),()=>toast('Could not copy: select the command instead'));
});
