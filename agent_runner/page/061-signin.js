/* --- F543: Runner Home's Devices page, Sign-in devices: invite a phone or browser to sign in with a passkey (its name,
   the projects it may see; the one-time link and its QR code), list the devices that have one and remove one.
   /passkeys, /passkeys/invite, /passkeys/remove (home.py, F525b) take Runner Home's key only ------------------- */
const PK={devices:null,loading:false,err:'',pick:{},busy:false,link:'',minutes:0,linkName:'',sure:''};
async function pkPost(path,body){
  try{const r=await fetch(tq(HB+path),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});
    if(r.status===404)return{ok:false,off:true};  // F729b: the route is gone while passkeys are off
    return await r.json()}catch(e){return{ok:false,out:`Could not reach Runner Home: ${plainErr(e)}`}}}
async function pkLoad(){
  if(PK.loading)return;PK.loading=true;
  const d=await pkPost('passkeys');PK.loading=false;
  PK.off=!d.ok&&d.off;  // F729b: passkeys are off on the server: hide the section
  if(d.ok){PK.devices=d.devices||[];PK.err=''}else{PK.devices=PK.devices||[];PK.err=d.out||'The sign-in devices could not be read.'}
  render(true);
}
async function pkInvite(){
  if(PK.busy)return;PK.busy=true;PK.err='';render(true);
  const name=String(S.f.pkname||'').trim(), projects=Object.keys(PK.pick).filter(k=>PK.pick[k]);
  const d=await pkPost('passkeys/invite',{name,projects});PK.busy=false;
  if(d.ok){PK.link=location.origin+d.path;PK.minutes=d.minutes||0;PK.linkName=name||'Device';S.f.pkname='';PK.pick={}}
  else PK.err=d.out||'The invite could not be made.';
  render(true);
}
async function pkRemove(id){
  PK.sure='';PK.busy=true;render(true);
  const d=await pkPost('passkeys/remove',{id});PK.busy=false;
  if(!d.ok){PK.err=d.out||'The device could not be removed.';render(true);return}
  toast('Device removed');pkLoad();
}
const pkName=k=>{const p=projectsNow().find(x=>x.key===k);return p&&p.name||k};
function pkDeviceRow(d){
  const sees=(d.projects||[]).length?d.projects.map(pkName).join(', '):'no project';
  const sure=PK.sure===d.id;
  return `<div class="srow" data-k="pkdev:${esc(d.id)}"><div class="row"><span class="grow"><b>${esc(d.name)}</b><div class="small">Sees ${esc(sees)}</div></span>${sure?'':`<button class="btn" data-pkremove="${esc(d.id)}"${PK.busy?' disabled':''}>Remove</button>`}</div>
    ${sure?`<div class="row"><span class="grow small">Remove ${esc(d.name)}? It is signed out and its passkey stops working.</span><div class="btns"><button class="btn bad" data-pkremoveyes="${esc(d.id)}"${PK.busy?' disabled':''}>Remove</button><button class="btn" data-pkremoveno>Cancel</button></div></div>`:''}</div>`;
}
function pkInviteHTML(){
  if(PK.link)return card(`<div class="small">Open this link on ${esc(PK.linkName)} within ${PK.minutes||10} minutes, or point its camera at the code. It works once.</div>
    <div class="pkqr">${qrSVG(PK.link,'QR code of the invite link')}</div><div class="small pklink">${esc(PK.link)}</div>
    <div class="btns"><button class="btn" data-pkcopy>Copy link</button><button class="btn" data-pkdone>Done</button></div>`,'','data-k="pkinvite"');
  const ps=projectsNow(), https=location.protocol==='https:';
  return card(`<div class="small">${https?'Invite a phone or browser to sign in with a passkey (Face ID or fingerprint), with no key in its link.':'Passkeys work over https only: open Runner Home at its Tailscale address to invite a device.'}</div>
    <input class="fld" data-f="pkname" placeholder="Device name, like Rycs's iPhone" aria-label="Device name" maxlength="60" value="${esc(S.f.pkname||'')}">
    <div class="small">Projects it may see</div>
    ${ps.length?ps.map(p=>`<label class="devtick"><input type="checkbox" data-pkproj="${esc(p.key)}"${PK.pick[p.key]?' checked':''}> <span>${esc(p.name||p.key)}</span></label>`).join(''):'<div class="small">No projects yet.</div>'}
    <div class="btns"><button class="btn acc" data-pkinvite${PK.busy||!https?' disabled':''}>${PK.busy?'Making the invite…':'Make an invite'}</button></div>`,'','data-k="pkinvite"');
}
/* the section under Devices: what devicesHTML() adds after the machines */
function signInHTML(){
  if(!HOME_PAGE)return '';
  if(PK.devices===null&&!PK.loading)setTimeout(pkLoad,0);
  const ds=PK.devices;
  if(ds===null||PK.off)return '';  // F729b: nothing until the server says passkeys are on
  return `<div class="sec">Sign-in devices<span class="ln"></span></div>${PK.err?card(`<div class="small"><span class="v-bad">${esc(PK.err)}</span></div>`,'','data-k="pkerr"'):''}
    ${ds===null?emptyCard('Loading…'):ds.length?card(ds.map(pkDeviceRow).join(''),'','data-k="pkdevs"'):emptyCard('No device signs in with a passkey yet.')}${pkInviteHTML()}`;
}
document.addEventListener('change',e=>{const x=e.target.closest&&e.target.closest('[data-pkproj]');if(x)PK.pick[x.dataset.pkproj]=x.checked});
document.addEventListener('click',e=>{
  const q=s=>e.target.closest&&e.target.closest(s);let x;
  if(q('[data-pkinvite]'))pkInvite();
  else if(x=q('[data-pkremove]')){PK.sure=x.dataset.pkremove;render(true)}
  else if(x=q('[data-pkremoveyes]'))pkRemove(x.dataset.pkremoveyes);
  else if(q('[data-pkremoveno]')){PK.sure='';render(true)}
  else if(q('[data-pkdone]')){PK.link='';pkLoad()}
  else if(q('[data-pkcopy]'))(navigator.clipboard?navigator.clipboard.writeText(PK.link):Promise.reject()).then(()=>toast('Link copied'),()=>toast('Could not copy: select the link instead'));
});
