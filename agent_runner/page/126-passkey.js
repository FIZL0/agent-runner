/* --- F528: Settings > Sign-in: register a passkey (Face ID, fingerprint) so the Home Screen app signs in without the
   token in its link (passkey.py). Passkeys need https: the Tailscale address. Not through outbox(): a resend would ask
   the device for a second passkey ------------------------------------------------------------------------------- */
Object.assign(S,{passkey:''});  // '', 'going', 'on', or why it could not
const passkeyCan=()=>!!window.PublicKeyCredential&&location.protocol==='https:';
/* F729b: the server's off-switch (passkey.PASSKEYS_ON): off, its passkey/register route is gone, so ask it once and
   show nothing until it answers with a challenge */
let passkeysOn=null;
function passkeyProbe(){
  passkeysOn=false;
  fetch(tq('passkey/register')).then(r=>r.ok?r.json():{}).then(o=>{if(o&&o.challenge){passkeysOn=true;render(true)}},()=>{});
}
function passkeyHTML(){
  if(HOME_PAGE)return '';
  if(passkeysOn===null)passkeyProbe();
  if(!passkeysOn)return '';
  const st=S.passkey,going=st==='going';
  const why=!passkeyCan()?'Passkeys work over https only: open the run page at its Tailscale address to add one.'
    :st==='on'?'Added: on this device, open the app and sign in with Face ID or your fingerprint, no link needed.'
    :st&&!going?st:'Sign in on this device with Face ID or your fingerprint instead of the link.';
  const btn=passkeyCan()?`<button class="btn" data-passkeyon${going?' disabled':''}>${going?'Adding…':'Add a passkey'}</button>`:'';
  return `<div class="sec">Sign-in<span class="ln"></span></div>${card(`<div class="row"><span class="grow small">${esc(why)}</span>${btn}</div>`,'','data-k="sett:passkey"')}`;
}
const pkB64=a=>btoa(String.fromCharCode(...new Uint8Array(a))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
async function passkeyOn(){
  if(S.passkey==='going'||!passkeyCan())return;
  S.passkey='going';render(true);
  try{
    const o=await(await fetch(tq('passkey/register'))).json();if(!o.challenge)throw new Error(o.out||'The run did not answer.');
    const c=await navigator.credentials.create({publicKey:{...o,challenge:pushKey(o.challenge),user:{...o.user,id:pushKey(o.user.id)},
      excludeCredentials:o.excludeCredentials.map(x=>({...x,id:pushKey(x.id)}))}});
    const j=await(await fetch(tq('passkey/register'),{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({clientDataJSON:pkB64(c.response.clientDataJSON),attestationObject:pkB64(c.response.attestationObject),label:navigator.platform||''})})).json();
    if(!j.ok)throw new Error(j.out||'The run did not keep it.');
    S.passkey='on';toast('Passkey added');
  }catch(e){S.passkey=String(e.message||e)}
  render(true);
}
document.addEventListener('click',e=>{if(e.target.closest&&e.target.closest('[data-passkeyon]'))passkeyOn()});
