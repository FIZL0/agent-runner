/* --- F575: Settings' 'This device' section: the device file (~/.config/agent-runner/runner.toml), laid over every project's
   runner.toml on this machine. Each value shows where the value in force here comes from; Save writes one key to the file. */
const DEVSET_SOURCE={device:'in force',local:'runner.local.toml wins here',env:'AGENT_RUNNER_HOME wins here',repo:'in force'};
function devsetLoad(force){
  if((S.devset&&!force)||typeof fetch!=='function'||typeof tq!=='function')return;S.devset={...(S.devset||{}),going:true};
  fetch(tq('device-settings')).then(r=>r.json()).then(j=>{S.devset=j.ok?{file:j.file,values:j.values}:{err:j.out||'The device file could not be read.',values:[]}})
    .catch(()=>{S.devset={err:'The run did not answer.',values:[]}}).then(()=>render(true));
}
const devsetShow=v=>typeof v==='string'?v:JSON.stringify(v);
function deviceFileHTML(){
  if(HOME_PAGE)return '';
  devsetLoad();
  const d=S.devset||{}, vals=d.values||[];
  const rows=vals.map(v=>{const id=`${v.table}.${v.key}`;return `<div class="srow" data-k="devset:${esc(id)}"><div class="row"><span class="grow setkey">${esc(id)} = ${esc(devsetShow(v.value))}</span><span class="tag${v.source==='device'?'':' warn'}">${esc(DEVSET_SOURCE[v.source]||v.source)}</span><button class="btn" data-devsetedit="${esc(id)}" data-val="${esc(devsetShow(v.value))}" aria-label="Change ${esc(id)}">Change</button></div></div>`}).join('');
  const form=`<div class="row"><input class="fld" data-f="devname" placeholder="table.key, as run.home" aria-label="Setting name"><input class="fld grow" data-f="devval" placeholder="value" aria-label="Value"><button class="btn pri" data-devsetsave${d.going?' disabled':''}>Save on this device</button></div>`;
  return `<div class="sec">This device<span class="ln"></span></div>${card(`<div class="small">${esc(d.err||`Every project on this device: ${d.file||'…'}`)}</div>${rows||'<div class="small">Nothing set yet.</div>'}${form}`,'','data-k="sett:devicefile"')}`;
}
async function devsetSave(){
  const name=String(S.f.devname||'').trim(), value=String(S.f.devval||'');
  if(!/^[\w-]+\.[\w-]+$/.test(name))return toast('Name a setting as table.key, as run.home',true);
  S.devset={...(S.devset||{}),going:true};render(true);
  try{const j=await(await fetch(tq('device-settings'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,value})})).json();
    if(!j.ok)throw new Error(j.out||'The run did not keep it.');S.devset={file:j.file,values:j.values};S.f.devname='';S.f.devval='';toast(`${name} saved on this device`);
  }catch(e){S.devset={...S.devset,going:false};toast(String(e.message||e),true)}
  render(true);
}
document.addEventListener('click',e=>{
  const t=e.target.closest&&e.target.closest('[data-devsetsave],[data-devsetedit]');if(!t)return;
  if(t.dataset.devsetedit){S.f.devname=t.dataset.devsetedit;S.f.devval=t.dataset.val;render(true);return}
  devsetSave();
});
