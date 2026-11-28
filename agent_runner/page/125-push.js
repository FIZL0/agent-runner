/* --- F524: Settings > Notifications: Web Push for what needs you (web_push.py). iOS lets only an app added to the Home
   Screen subscribe, and only from a tap; the page says in view (push/seen), so no push comes while it is open ------------ */
Object.assign(S,{push:''});  // '', 'going', 'on', or why it could not
const pushCan=()=>'serviceWorker'in navigator&&'PushManager'in window&&'Notification'in window;
function pushHTML(){
  if(HOME_PAGE)return '';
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
function pushSeen(){if(HOME_PAGE)return;try{fetch(tq('push/seen'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({visible:document.visibilityState==='visible'}),keepalive:true}).catch(()=>{})}catch(e){}}
document.addEventListener('visibilitychange',pushSeen);
setInterval(()=>{if(document.visibilityState==='visible')pushSeen()},30000);
pushSeen();
