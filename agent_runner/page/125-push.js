/* --- F524: Settings > Notifications: Web Push for what needs you (web_push.py). iOS lets only an app added to the Home
   Screen subscribe, and only from a tap; the page says in view (push/seen), so no push comes while it is open ------------ */
Object.assign(S,{push:''});  // '', 'going', 'on', or why it could not
const pushCan=()=>'serviceWorker'in navigator&&'PushManager'in window&&'Notification'in window;
function pushHTML(){
  const st=S.push||(pushCan()&&Notification.permission==='granted'?'on':''), going=st==='going';
  const why=!pushCan()?'This browser cannot get notifications here. On an iPhone, add the app to the Home Screen and open it from there.'
    :st==='on'?'On: a notification comes when something needs you, a task is stuck or finishes, or a release is out, while the app is not open.'
    :st&&!going?st:'A notification when something needs you, a task is stuck or finishes, or a release is out.';
  const btn=pushCan()?`<button class="btn" data-pushon${going?' disabled':''}>${going?'Turning on…':st==='on'?'Turn on again':'Turn on notifications'}</button>`:'';
  return `<div class="sec">Notifications<span class="ln"></span></div>${card(`<div class="row"><span class="grow small">${esc(why)}</span>${btn}</div>`,'','data-k="sett:push"')}`;
}
const pushKey=k=>{const s=atob(k.replace(/-/g,'+').replace(/_/g,'/')+'='.repeat((4-k.length%4)%4));return Uint8Array.from(s,c=>c.charCodeAt(0))};
async function pushOn(){
  if(S.push==='going'||!pushCan())return;
  S.push='going';render(true);
  try{
    if(await Notification.requestPermission()!=='granted')throw new Error('Notifications are not allowed: allow them in the phone’s settings for this app.');
    const reg=await navigator.serviceWorker.register(tq('sw.js'));await navigator.serviceWorker.ready;
    const k=await(await fetch(tq('push/key'))).json();if(!k.ok)throw new Error('The run did not give its push key.');
    const sub=await reg.pushManager.getSubscription()||await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:pushKey(k.key)});
    const j=await(await fetch(tq('push/subscribe'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subscription:sub.toJSON()})})).json();
    if(!j.ok)throw new Error(j.out||'The run did not keep it.');
    S.push='on';toast('Notifications are on');
  }catch(e){S.push=String(e.message||e)}
  render(true);
}
document.addEventListener('click',e=>{if(e.target.closest&&e.target.closest('[data-pushon]'))pushOn()});
/* the page in view: no push for what it shows anyway */
function pushSeen(){try{fetch(tq('push/seen'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({visible:document.visibilityState==='visible'}),keepalive:true}).catch(()=>{})}catch(e){}}
document.addEventListener('visibilitychange',pushSeen);
setInterval(()=>{if(document.visibilityState==='visible')pushSeen()},30000);
pushSeen();
/* --- F524a: the one-time 'Turn on notifications?' card, opened installed (display-mode standalone) with no push
   subscription yet. Turn on asks permission only after the tap (iOS needs it); Not now is kept in localStorage --------- */
const PUSH_ASKED='pushCardNotNow';
const pushStandalone=()=>(window.matchMedia&&matchMedia('(display-mode: standalone)').matches)||navigator.standalone===true;
async function pushCard(){
  try{
    if(!pushCan()||!pushStandalone()||localStorage.getItem(PUSH_ASKED)||Notification.permission==='denied')return;
    const reg=await navigator.serviceWorker.getRegistration();
    if(reg&&await reg.pushManager.getSubscription())return;
    if(document.querySelector('[data-pushcard]'))return;
    const d=document.createElement('div');d.className='notice';d.setAttribute('data-pushcard','');
    // a real card: solid surface, border, padding, above the safe-area inset; the body keeps room for it so nothing is covered
    d.style.cssText='position:fixed;left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom));z-index:50;'
      +'background:var(--surface,#fff);color:var(--fg,inherit);border:1px solid var(--line2,#ccc);border-radius:var(--r-l,16px);'
      +'padding:14px 16px;box-shadow:0 6px 24px var(--shadow,rgba(0,0,0,.15));max-width:560px;margin:0 auto';
    d.innerHTML='<div style="margin-bottom:10px"><b>Turn on notifications?</b><div class="small">One comes when something needs you, a task is stuck or finishes, or a release is out.</div></div>'
      +'<div style="display:flex;gap:8px;justify-content:flex-end"><button class="btn" data-pushcard-no>Not now</button><button class="btn pri" data-pushcard-on>Turn on</button></div>';
    const pad=document.body.style.paddingBottom;
    const close=()=>{d.remove();document.body.style.paddingBottom=pad;localStorage.setItem(PUSH_ASKED,'1')};
    d.addEventListener('click',e=>{
      if(e.target.closest('[data-pushcard-on]')){close();pushOn()}
      else if(e.target.closest('[data-pushcard-no]'))close();
    });
    document.body.appendChild(d);
    document.body.style.paddingBottom=`calc(${d.offsetHeight+24}px + env(safe-area-inset-bottom))`;
  }catch(e){}
}
setTimeout(pushCard,1500);
