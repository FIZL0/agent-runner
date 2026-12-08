/* --- F693: Runner Home's Devices page, Trusted networks: the networks whose devices open Runner Home (and every run
   in it) without the key, one per line; /trusted (home_page.py) reads and saves them, with Runner Home's key only - */
const TN={nets:null,loading:false,busy:false,err:'',open:false};
async function tnPost(body){
  try{const r=await fetch(tq(HB+'trusted'),body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});
    return await r.json()}catch(e){return{ok:false,out:`Could not reach Runner Home: ${plainErr(e)}`}}}
async function tnLoad(){
  if(TN.loading)return;TN.loading=true;
  const d=await tnPost();TN.loading=false;
  if(d.ok){TN.nets=d.networks||[];TN.err=''}else{TN.nets=TN.nets||[];TN.err=d.out||'The trusted networks could not be read.'}
  render(true);
}
async function tnSave(){
  if(TN.busy)return;TN.busy=true;TN.err='';render(true);
  const networks=String(S.f.tnlist||'').split(/[\n,]/).map(s=>s.trim()).filter(Boolean);
  const d=await tnPost({networks});TN.busy=false;
  if(d.networks)TN.nets=d.networks;
  if(d.ok){TN.open=false;toast('Trusted networks saved')}else TN.err=d.out||'The trusted networks could not be saved.';
  render(true);
}
/* the section under Devices, after Sign-in devices */
function trustHTML(){
  if(!HOME_PAGE)return '';
  if(TN.nets===null&&!TN.loading)setTimeout(tnLoad,0);
  const ns=TN.nets, err=TN.err?`<div class="small"><span class="v-bad">${esc(TN.err)}</span></div>`:'';
  const head=`<div class="sec">Trusted networks<span class="ln"></span></div>`;
  if(ns===null)return head+emptyCard('Loading…');
  if(!TN.open)return head+card(`<div class="small">${ns.length?'A device on one of these opens Runner Home, and every run in it, without the key.':'None: every device needs the key.'}</div>
    ${ns.map(n=>`<div class="row"><span class="grow ell"><code>${esc(n.name)}</code>${n.problem?` <span class="small v-warn">not a network: ignored</span>`:''}</span></div>`).join('')}${err}
    <div class="btns"><button class="btn" data-tnedit>Edit</button></div>`,'','data-k="tnlist"');
  return head+card(`<div class="small">One per line: <code>all</code> (no key anywhere), <code>tailnet</code>, a network like <code>192.168.1.0/24</code>, or a host name. Empty: the key is always needed.</div>
    <textarea class="fld" data-f="tnlist" rows="4" aria-label="Trusted networks" autocapitalize="off" autocorrect="off" spellcheck="false">${esc(S.f.tnlist||'')}</textarea>${err}
    <div class="btns"><button class="btn acc" data-tnsave${TN.busy?' disabled':''}>${TN.busy?'Saving…':'Save'}</button><button class="btn" data-tncancel>Cancel</button></div>`,'','data-k="tnedit"');
}
document.addEventListener('click',e=>{
  const q=s=>e.target.closest&&e.target.closest(s);
  if(q('[data-tnedit]')){S.f.tnlist=(TN.nets||[]).map(n=>n.name).join('\n');TN.open=true;TN.err='';render(true)}
  else if(q('[data-tnsave]'))tnSave();
  else if(q('[data-tncancel]')){TN.open=false;TN.err='';render(true)}
});
