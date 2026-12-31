/* --- F150: Home's actions (start, pause, slots, stop): an outbox of their own, shared by every page of this Home, so one
   started before a switch to another project is still followed there. Home runs each cid once, so any tab may send it */
const HO_KEY='ar-outbox:@home', HO={busy:new Set(),kept:true,timer:0,wait:2000};
S.hob=HB?obParse(store.get(HO_KEY)):[];
function homeLoad(){if(HB&&HO.kept)S.hob=obParse(store.get(HO_KEY))}
function homeChange(fn){homeLoad();S.hob=fn(S.hob);const t=S.hob.length?JSON.stringify(S.hob):'';store.set(HO_KEY,t);HO.kept=store.get(HO_KEY)===t}
function homeAct(key,name,arg,say){
  homeChange(b=>obAdd(b.filter(x=>!(x.state==='failed'&&x.args.project===key&&x.name===name)),{cid:newCid(),name,args:{project:key,...(arg?{arg:String(arg)}:{})},state:'sending',err:'',at:Date.now(),say}));
  render(true);homeDrain();
}
/* one at a time per project; a start, which is slow, holds up no other project */
function homeDrain(){clearTimeout(HO.timer);homeLoad();for(const k of new Set(S.hob.map(x=>x.args.project)))homeSend(k)}
async function homeSend(key){
  if(HO.busy.has(key))return;HO.busy.add(key);
  try{
    for(let it;homeLoad(),(it=obNext(S.hob.filter(x=>x.args.project===key)));){
      let j;
      try{const r=await fetch(tq(HB+'act'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...it.args,name:it.name,cid:it.cid})});
        if(r.status>=500)throw new Error(`HTTP ${r.status}`);
        j=await r.json()}
      catch(e){HO.timer=setTimeout(homeDrain,HO.wait);HO.wait=Math.min(HO.wait*2,30000);obDraw();return}
      HO.wait=2000;homeLoad();
      if(!S.hob.some(x=>x.cid===it.cid))continue;  // discarded while it went
      homeChange(b=>obSettle(b,it.cid,j,''));
      homeDone(it,j);
    }
  }finally{HO.busy.delete(key)}
  render(true);
}
function homeDone(it,j){
  const key=it.args.project;
  if(!j||!j.ok){toast(homeSaid(it.name,it.args.arg,it.say,j),true);return}
  if(it.name==='start')H.begun[key]=Date.now();else if(it.name==='stop')delete H.begun[key];
  H.turn++;  // a list asked for before this is older than it
  H.projects=H.projects&&H.projects.map(p=>p.key===key?projectDid(p,it.name,it.args.arg):p);
  const p0=(H.projects||[]).find(p=>p.key===key), said=homeSaid(it.name,it.args.arg,it.say,j,p0&&p0.slots);if(said)toast(said);  // B851c: no raw output; none when the card shows it
  loadProjects();
}
const homeHas=cid=>S.hob.some(x=>x.cid===cid);
function homeRetry(cid){homeChange(b=>obRetry(b,cid,newCid(),''));render(true);homeDrain()}
addEventListener('storage',e=>{if(e.key===HO_KEY){homeLoad();render(true)}});
addEventListener('online',()=>homeDrain());
/* --- F150: Runner Home in the app (option D of K7's page): All projects is the sidebar's first row; tapping it turns the
   sidebar into the project list and the main page into the Overview; a project turns it back. The level is the view */
const homeNeeds=()=>needsOf(H.projects);
const projectsNow=()=>(H.projects||[]).map(p=>projectNow(H.begun[p.key]&&(p.state||'off')==='off'&&Date.now()-H.begun[p.key]<START_MS?{...p,starting:true}:p,S.hob));
const START_MS=90000;  // how long a run that was started reads as starting
const atAll=()=>S.view==='projects'&&!S.thread;
/* the view last open in this tab ('' in a chat): what goDown falls back on. A switch to another project opens its Home (F203) */
const TAB_KEY='ar-tab', LEVEL_KEY='ar-level';
const lastTab=()=>{const v=tabStore.get(TAB_KEY);return NAV.some(n=>n[0]===v)?v:''};
const rowsNow=()=>switcherRows(projectsNow(),HKEY,HB,T);
const projectHref=key=>projectHome(HB,key,T);
/* the list's level or the project's, drawn, and slid when it is another one than before */
let level='';
function sideShow(h,to){
  const el=$('side'), was=level, calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
  if(was!==to){
    if(!was&&to==='in'&&tabStore.get(LEVEL_KEY)==='all'&&HB&&H.projects&&!oneProject(H.projects)){sideHTML(allSide(),true);level='all';return sideShow(h,to)}  // it came from another page's list
    level=to;tabStore.set(LEVEL_KEY,to);
    for(const g of el.querySelectorAll('.sghost'))g.remove();
    el.classList.remove('up');
    if(was&&!calm){
      const g=$('sidein').cloneNode(true);g.removeAttribute('id');g.classList.add('sghost');g.setAttribute('aria-hidden','true');g.inert=true;g.style.top=-el.scrollTop+'px';
      for(const x of g.querySelectorAll('[id]'))x.removeAttribute('id');
      el.appendChild(g);if(to==='in')g.classList.add('out');else el.classList.add('up');
      g.addEventListener('animationend',()=>g.remove());$('sidein').addEventListener('animationend',()=>{g.remove();el.classList.remove('up')},{once:true});
      setTimeout(()=>{g.remove();if(level===to)el.classList.remove('up')},400);
    }
    scrollStop(el);
    if(was==='in')S.sideAt=el.scrollTop;
    sideHTML(h,true);el.scrollTop=to==='in'?S.sideAt||0:0;
  }else sideHTML(h);
  if(el._run&&el._to!==S.drawer&&!SW)runStop(el);
  el.classList.toggle('open',S.drawer);$('scrim').classList.toggle('on',S.drawer);
}
const meRow=(name,sub)=>`<div class="me"><div class="av">${esc((name||'?').charAt(0).toUpperCase())}</div><div class="grow"><span class="ell">${esc(name||'this machine')}</span><div class="sub">${sub}</div></div></div>`;
/* a project's level starts with the way up: its count is what needs you in the other projects */
function allRow(){
  if(!HB||oneProject(H.projects))return brand();
  const n=needsOf(H.projects,HKEY)+H.alerts.length, cur=(H.projects||[]).find(p=>p.key===HKEY);
  return `<button class="ni allp" data-up title="All projects">${I.back}All projects${n?`<span class="n" data-k="n:all" data-roll data-v="${n}" title="need you in other projects">${n}</span>`:''}</button>${H.opening&&H.opening!==HKEY?`<div class="slevel opening"><span class="livedot"></span> Opening ${esc((projectOf(H.opening)||{}).name||H.opening)}…</div>`:`<div class="slevel">${esc(cur&&cur.name||S.snap.project||HKEY)}</div>`}`;
}
function allSide(){
  const ds=typeof devSide==='function'?devSide():null;  // B1052: another device open: its projects, its name
  const rows=ds?switcherRows((ds.list||[]).map(p=>projectNow(p,[])),'',HB,T):rowsNow(), n=homeNeeds()+H.alerts.length;let i=0;
  const row=r=>{const k=++i, opens=H.opening===r.key, hint=k<10?` title="Alt+${k}"`:'';
    if(ds){const tag=ds.home?'a':'div';  // B1089: a row opens the project on that device's Home
      return `<${tag} class="prow ${r.group}"${ds.home?` href="${esc(projectLink(ds.home,r.key,ds.t))}"`:''} data-k="dp:${esc(r.key)}"><span class="pdot ${esc(r.group)}"></span><span class="t">${esc(r.name)}</span>${['running','idle','off'].includes(r.said)?'':`<span class="st">${esc(r.said)}</span>`}</${tag}>`}
    return `<a class="prow ${r.on?'on ':''}${opens?'opening ':''}${r.group}" href="${esc(r.href)}" data-pkey="${esc(r.key)}" data-k="p:${esc(r.key)}"${hint}><span class="pdot ${esc(r.group)}"></span><span class="t">${esc(r.name)}</span>${opens?`<span class="st">${OPENING}</span>`:['running','idle','off'].includes(r.said)?'':`<span class="st">${esc(r.said)}</span>`}${r.needs?`<span class="n" data-k="n:p:${esc(r.key)}" data-roll data-v="${r.needs}" title="needs you">${r.needs}</span>`:''}</a>`};
  return `<div class="slevel">All projects</div><div class="nav"><button class="ni ${H.tab!=='devices'?'on':''}" data-alltab="">${I.projects}Overview${n?`<span class="n" data-k="n:over" data-roll data-v="${n}">${n}</span>`:''}</button></div>
    <div class="plist">${(ds?ds.list:H.projects)===null?'<div class="none">Loading…</div>':PGROUPS.map(([g,label])=>{const rs=rows.filter(r=>r.group===g);return rs.length?`<div class="shead">${label}</div>${rs.map(row).join('')}`:''}).join('')||'<div class="none">No projects</div>'}</div>
    <div class="nav"><button class="ni ${H.tab==='devices'?'on':''}" data-alltab="devices">${I.tools}Devices</button></div>${ds?meRow(ds.machine||devName(),'Device'):meRow(H.machine,'Runner Home')}`;
}
/* a project with no run up: its name and state, the way up, and nothing of a run */
function offSide(){const p=projectOf(HKEY);
  return `${allRow()}<div class="nav"><button class="ni on" data-view="home">${I.home}${p?esc(projectState(p)).replace(/^./,c=>c.toUpperCase()):'Project'}</button></div>${meRow(H.machine,'Runner Home')}`}
const projectOf=key=>projectsNow().find(p=>p.key===key);
/* up to the list, with Back to come down again (the drawer stays open), and down to the open project where it was left */
function goUp(stay,keys){
  if(atAll()||!HB||oneProject(H.projects))return;
  S.below={v:S.view,t:S.thread,c:S.ctx};H.tab='';tabStore.set('ar-alltab','');devSet('');
  if(!stay)try{history.pushState({level:'all'},'')}catch(e){}
  const open=S.drawer;goView('projects');if(open){S.drawer=true;render(true)}
  if(keys)focusSide('[data-alltab]');
  loadProjects();loadDevices();
}
function goDown(stay,keys){
  if(!atAll()||!HKEY)return;
  const p=!HOME_PAGE&&!stay&&projectOf(HKEY);if(p&&projectGroup(p)==='off'&&!p.starting&&!p.page){openProject(HKEY,projectLink(HB,HKEY,T));return}  // its run ended meanwhile and nothing serves its page (F402b2): its page as it is off
  const b=S.below||{v:lastTab()||'home',t:null,c:null};S.below=null;
  if(!stay)try{history.pushState({level:'in'},'')}catch(e){}
  if(b.t){S.view=viewOf(b.v);S.ctx=b.c;open(b.t)}else goView(b.v==='projects'?'home':b.v);
  if(keys)focusSide('[data-up]');
}
function focusSide(s){const el=$('sidein').querySelector(s);if(el)el.focus({preventScroll:true})}
addEventListener('popstate',e=>{if(e.state&&e.state.level==='all'){goUp(true);devPlace(e.state)}else if(atAll())goDown(true)});
function goProject(r){if(r.on)atAll()?goDown():0;else openProject(r.key,r.href)}
/* B769b: a pressed project is marked as opening at once, until its page comes. A load that fails without leaving this page
   says so only where there is a Navigation API, so the mark also goes after OPEN_MS; navigateerror of a load that a newer
   press replaced comes while that press starts its own */
const OPEN_MS=20000, OP={timer:0,going:false,said:''};
function openProject(key,href){
  openingHush();clearTimeout(OP.timer);H.opening=key;OP.timer=setTimeout(openingEnd,OPEN_MS);
  render(true);
  if(!openingSeen()){const p=projectOf(key);toast(OP.said=`Opening ${p&&p.name||key}…`);clearTimeout(toast.h)}  // it stays as long as the mark
  OP.going=true;try{location.href=href}finally{setTimeout(()=>{OP.going=false},0)}
}
function openingHush(){if(OP.said&&$('toast').textContent===OP.said)$('toast').hidden=true;OP.said=''}
function openingEnd(){clearTimeout(OP.timer);openingHush();if(!H.opening)return;H.opening='';render(true)}
/* the mark is on screen: a number key also opens a project from where no row or card of it shows */
const openingSeen=()=>[...document.querySelectorAll('.opening')].some(el=>{const b=el.getBoundingClientRect();return b.width>0&&b.right>0&&b.left<innerWidth&&b.bottom>0&&b.top<innerHeight});
const OPENING='<span class="livedot"></span> Opening…';
addEventListener('pageshow',openingEnd);
if(window.navigation&&navigation.addEventListener)navigation.addEventListener('navigateerror',()=>{if(!OP.going)openingEnd()});
/* B153: the run's own page top-left: the project's name, a link to Runner Home when it is installed */
function brand(){const href=homeHref(HB,T,S.snap.home,location), inner=`<div class="logo">${LOGO_SVG}</div><b>${esc(PN())}</b>`;
  return href?`<a class="brand" href="${esc(href)}" title="Runner Home: every project's run">${inner}</a>`:`<div class="brand">${inner}</div>`}
function meterHTML(m){const pct=Math.max(0,Math.min(100,+m.pct||0)), c=pct>=90?'b':pct>=75?'w':'';
  return `<div class="meter"><span>${esc(m.name)}</span><div class="bar"><i class="${c}" style="width:${pct}%"></i></div><span class="r">${esc(m.said)}</span></div>`}
const hobOf=(key)=>(S.hob||[]).filter(x=>x.args.project===key&&x.state==='failed').map(x=>`<div class="row obstand failed" data-k="ob:${esc(x.cid)}"><div class="grow"><div>${esc(x.say)}</div><div class="small">Not done: ${esc(x.err||'it did not work')}</div></div><div class="btns">${obBtns(x)}</div></div>`).join('');
function mainBtn(p){const b=projectMain(p);
  return !b?'':b.open?`<a class="btn${H.opening===p.key?' busy':''}" href="${esc(projectHref(p.key))}" data-pkey="${esc(p.key)}">Open</a>`:`<button class="btn${b.busy?' busy':' pri'}" ${b.busy?'disabled':''} data-pact="${b.a}" data-pkey="${esc(p.key)}">${b.label}</button>`}
const dotsBtn=p=>`<button class="btn" data-projmore="${esc(p.key)}" aria-label="More for ${esc(p.name||p.key)}" title="More">…</button>`;
function landedLine(p){const n=p.landed_n||(p.landed||[]).length;return n?`<div class="small">${n} landed today</div>`:''}  // F687: a count; the titles are on its page
/* the project's warnings: no settings found, a wrong [run] agent */
const projectWarn=p=>[p.no_settings,p.agent_problem].filter(Boolean).map(w=>`<div class="small"><span class="v-warn">${esc(w)}</span></div>`).join('');
function projectCard(p){
  const off=projectGroup(p)==='off', opens=H.opening===p.key, words=opens?OPENING:esc(projectWords(p)), tasks=p.running||[], name=`<a class="pname grow ell" href="${esc(projectHref(p.key))}" data-pkey="${esc(p.key)}">${esc(p.name||p.key)}</a>`;
  const warn=projectWarn(p);
  return card(`<div class="row"><span class="pdot ${projectGroup(p)}"></span>${name}${off&&(p.left||opens)?`<span class="small">${words}</span>`:''}${(typeof releaseBtn==='function'&&releaseBtn(p))||mainBtn(p)}${pinBtn(p)}${dotsBtn(p)}</div>${typeof releaseLine==='function'?releaseLine(p):''}${off?'':
    `${tasks.length?`<div class="ptasks ell small" title="${esc(tasks.join(', '))}">${esc(tasks.map(id=>(p.titles||{})[id]||id).join(' · '))}</div>`:''}<div class="small">${words}</div>${landedLine(p)}`}${warn}${hobOf(p.key)}`,
    `pcard tap${off?' off':''}${opens?' opening':''}`,`data-pgo="${esc(projectHref(p.key))}" data-pkey="${esc(p.key)}" data-k="proj:${esc(p.key)}" data-v="${esc(projectState(p))}"`);
}
/* a thing that waits on the person, in any project: it opens there */
function askRow(a){const here=a.key===HKEY&&!HOME_PAGE;
  return card(`<div class="row"><div class="grow"><b class="ell2">${esc(a.what)}</b><div class="small">${esc(a.name)}${a.id?` · ${esc(a.id)}`:''}</div></div><a class="btn" href="${esc(projectLink(HB,a.key,T)+('#'+(a.id?'need-'+a.id:'home')))}"${here?` data-askhere="${esc(a.id)}"`:''}>Open</a></div>`,'need',`data-k="ask:${esc(a.key)}:${esc(a.id||a.what)}"`)}
function deviceCard(d){const v=d.verdict||{};
  return card(`<div class="row"><div class="grow"><b>${esc(d.host)}</b>${d.here?' <span class="small">· this one</span>':''}${devVerdict(v)}</div></div>${(d.meters||[]).map(meterHTML).join('')}${devAdviceHTML(d)}`,
    'tap devcard',`tabindex="0" role="button" data-devopen="${esc(d.id)}" data-k="device:${esc(d.id)}"`);
}
const ASKS_SHOWN=3;
const homeErr=()=>H.err?card(`<div class="small"><span class="v-bad">${esc(H.err)}</span></div><div class="btns"><button class="btn" data-pload>Retry</button></div>`):'';
function devicesHTML(){const ds=H.devices;
  return `<div class="col">${homeErr()}${ds===null?emptyCard('Loading…'):ds.length?ds.map(deviceCard).join('')+offLimitsHTML(ds):emptyCard('No devices.')}${typeof signInHTML==='function'?signInHTML():''}${typeof trustHTML==='function'?trustHTML():''}${typeof httpsOfferHTML==='function'?httpsOfferHTML():''}</div>`}  // F543, F693, F671
/* F854: devices a person marks off limits: no agent on any machine Home reaches may ssh to, copy to or launch on them */
const offOn=n=>(H.offLimits||[]).some(x=>x.toLowerCase()===String(n).toLowerCase());
function offLimitsHTML(ds){
  return card(`<b>Off limits</b><div class="small">Agents never ssh to, copy to or launch on these machines; a check only one can do waits for you.</div>${ds.map(d=>
    `<label class="it setrow"><span class="grow">${esc(d.host)}</span><input type="checkbox" role="switch" class="sw" data-offlimits="${esc(d.host)}" aria-label="${esc(d.host)} is off limits" ${offOn(d.host)?'checked':''}></label>`).join('')}`)}
function offLimitsSet(name,on){H.offLimits=(H.offLimits||[]).filter(x=>x.toLowerCase()!==name.toLowerCase()).concat(on?[name]:[]);render(true);
  const peers=(H.devices||[]).filter(d=>!d.here&&d.id&&d.id!=='local');
  Promise.all([homePost('off-limits',{name,on}),...peers.map(d=>homePost('dev/'+encodeURIComponent(d.id)+'/off-limits',{name,on}))])
    .then(rs=>{const bad=rs.filter(r=>!r.ok).length;if(bad)toast(`Not saved on ${bad} machine${bad>1?'s':''}`,true)})}
/* --- F687: All projects (option A of K45's page): a bar for every run (Pause all, Stop all), one Needs you card per
   project, projects with the most waiting first. `needs` says no ages, so an ask's age is from when this device first saw it */
const ASK_SEEN_KEY='ar-ask-seen', askKey=a=>a.key+' '+(a.id||a.what);
function askSeen(asks){if(!asks.length)return {};let o={};try{o=JSON.parse(store.get(ASK_SEEN_KEY)||'{}')||{}}catch(e){}
  const now=Date.now(), n={};for(const a of asks){const k=askKey(a);n[k]=+o[k]||now}
  if(H.projects&&H.projects.length&&JSON.stringify(o)!==JSON.stringify(n))store.set(ASK_SEEN_KEY,JSON.stringify(n));return n}
const byNeeds=ps=>{const order=projectOrder(ps), g=p=>PGROUPS.findIndex(x=>x[0]===projectGroup(p));
  return order.map((p,i)=>[p,i]).sort((x,y)=>g(x[0])-g(y[0])||(y[0].needs||0)-(x[0].needs||0)||x[1]-y[1]).map(x=>x[0])};
function projectNeedCard(p,seen){
  const asks=projectAsks([p]), n=p.needs||asks.length, at=a=>seen[askKey(a)]||Date.now();
  const old=Math.min(...asks.map(at)), top=asks.reduce((b,a)=>at(a)>at(b)?a:b,asks[0]), here=p.key===HKEY&&!HOME_PAGE;
  const age=agoWords(old), href=projectLink(HB,p.key,T)+'#'+(top.id?'need-'+top.id:'home');
  const h=PA.held.get(p.key), held=h&&h.id===top.id, it=p.items&&top.id&&p.items[top.id], name=esc(p.name||p.key);
  /* F870c: the shared card's layout: who and how many on the top line, Snooze in the corner, the whole question at full
     width; a tap opens its popup here. An older runner's row has no `items`: a plain card with a link */
  const corner=`<div class="needcorner" role="group" aria-label="Snooze"><button type="button" class="icon" data-psnooze="${esc(p.key)}" aria-label="Snooze ${name}: off this list for a day" title="Snooze: off this list for a day">${I.clock||''}</button></div>`;
  const head=`<div class="small pneedtop"><b>${name}</b> · ${n} waiting${age&&age!=='now'?` · oldest ${esc(age)}`:''}</div>`;
  const more=n>1?`<a class="small pneedmore" href="${esc(projectLink(HB,p.key,T)+'#home')}">${n-1} more in ${name}</a>`:'';
  const link=`href="${esc(href)}"${here?` data-askhere="${esc(top.id)}"`:''}`;
  const status=held?`<div class="row" role="status"><span class="grow">Answering “${esc(h.name)}”</span><button type="button" class="btn" data-paundo="${esc(p.key)}">Undo</button></div>`:'';
  const body=!it?`<div class="pneedq">${esc(top.what)}</div>${status}<div class="btns"><a class="btn pri" ${link}>Open in ${name}</a></div>`
    :`<button type="button" class="pneedtap" data-pneedopen="${esc(p.key)}" aria-label="Open: ${esc(it.said||top.what)}">${it.label?`<span class="askkind small">${esc(projectAskKind(it.label))}</span>`:''}<span class="pneedq">${esc(it.said||top.what)}</span></button>${status}`;
  return card(corner+head+body+more,'need hascorner pneed',`data-k="pneed:${esc(p.key)}" data-v="${n}${held?' held':''}${it?'':' plain'}"`);
}
const projectAskKind=l=>({DECIDE:'Your pick',CONFIRM:'Check by hand',BLOCKED:'Needs your access'})[l]||l;
/* F870c: the popup of a project's shown item, on the Overview: its whole question, its answers (held with Undo, as on
   the card), and the way to the rest in its project */
function projectNeedSheet(){
  const p=projectOf(S.sheetArg);if(!p||!(p.asks||[]).length)return `<h2>Nothing waits</h2><div class="small">It was answered.</div>`;
  const asks=projectAsks([p]), seen=askSeen(asks), at=a=>seen[askKey(a)]||Date.now(), top=asks.reduce((b,a)=>at(a)>at(b)?a:b,asks[0]);
  const it=(p.items||{})[top.id]||{}, opts=top.id&&(p.options||{})[top.id]||[], h=PA.held.get(p.key), held=h&&h.id===top.id, n=p.needs||asks.length, name=esc(p.name||p.key);
  const href=projectLink(HB,p.key,T)+'#'+(top.id?'need-'+top.id:'home');
  const ans=held?`<div class="row" role="status"><span class="grow">Answering “${esc(h.name)}”</span><button type="button" class="btn" data-paundo="${esc(p.key)}">Undo</button></div>`
    :opts.length?`<div class="btns">${opts.map((o,i)=>`<button type="button" class="btn${o.rec?' pri':''}" data-papick="${i}" data-pakey="${esc(p.key)}" data-paid="${esc(top.id)}">${esc(o.name)}</button>`).join('')}</div>`:'';
  return `<h2>${name}${top.id?` · ${esc(top.id)}`:''}</h2>${it.label?`<div class="small">${esc(projectAskKind(it.label))}</div>`:''}<div class="pneedq">${esc(it.said||top.what)}</div>${ans}
    <div class="btns"><a class="btn${opts.length?'':' pri'}" href="${esc(href)}">Open in ${name}</a>${n>1?`<a class="btn" href="${esc(projectLink(HB,p.key,T)+'#home')}">${n-1} more in ${name}</a>`:''}</div>`;
}
if(typeof document!=='undefined')document.addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('[data-pneedopen]');if(!x||!x.dataset||!x.dataset.pneedopen)return;e.stopImmediatePropagation();
  SHEETS.pneed=projectNeedSheet;openSheet('pneed',x.dataset.pneedopen)});
/* F698: the newest question's options, answered in place: one waits out QUESTION_HOLD with Undo, then goes to its
   project as `plan confirm ID OPTION` (Home's 'answer' action). PA.held: project key -> {id, name, timer} */
const PA={held:new Map()};
function projectAnswerPick(key,id,i){
  const p=projectOf(key), o=p&&((p.options||{})[id]||[])[i];if(!o||PA.held.has(key))return;
  const h={id,name:o.name};h.timer=setTimeout(()=>{if(PA.held.get(key)!==h)return;PA.held.delete(key);homeAct(key,'answer',`${id} ${o.name}`,`Answer ${id}: ${o.name}`)},QUESTION_HOLD);
  PA.held.set(key,h);render(true);
}
function projectAnswerUndo(key){const h=PA.held.get(key);if(!h)return;clearTimeout(h.timer);PA.held.delete(key);render(true)}
/* F698: a stuck run (down with tasks on it, its main branch failing the gate, idle with tasks queued) on a card of its
   own at the top, with Restart */
const stuckCard=p=>card(`<div class="row"><div class="who">${I.alert}</div><div class="grow"><b>${esc(p.name||p.key)}</b><div class="small"><span class="v-bad">${esc(p.stuck)}</span></div></div><button type="button" class="btn pri" data-prestart="${esc(p.key)}">Restart</button></div>`,'need stuck',`data-k="stuck:${esc(p.key)}" data-v="${esc(p.stuck)}"`);
if(typeof document!=='undefined')document.addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('[data-papick],[data-paundo],[data-prestart]');const d=x&&x.dataset;if(!d||!('papick' in d||'paundo' in d||'prestart' in d))return;e.stopImmediatePropagation();
  if(d.prestart){const p=projectOf(d.prestart);homeAct(d.prestart,'restart','',`Restart: ${p&&p.name||d.prestart}`)}
  else if(d.paundo)projectAnswerUndo(d.paundo);else projectAnswerPick(d.pakey,d.paid,+d.papick)});
const STOPS={stop:'Let running tasks finish',stop_now:'Stop now'};
function allBar(ps){
  const up=ps.filter(p=>(p.state||'off')!=='off'), wk=weekMeter();if(!up.length&&!wk)return '';
  const n=up.reduce((s,p)=>s+(p.running||[]).length,0), use=H.usage?'':usageOf(S.snap&&S.snap.status), pause=up.some(p=>!p.paused), h=H.stopHeld;
  const top=!up.length?'':`<div class="row"><div class="grow small">${up.length} run${up.length===1?'':'s'} up · ${n} task${n===1?'':'s'} running${use?` · usage ${esc(use)}`:''}</div><button class="btn" data-allact="${pause?'pause':'resume'}">${pause?'Pause all':'Go on, all'}</button><button class="btn" data-allstop aria-expanded="${!!H.stopAsk}">Stop all</button></div>`;
  const gone=!h&&!H.stopAsk&&ps.filter(p=>p.stopping&&(p.state||'off')!=='off');
  const ask=h?`<div class="row" role="status"><span class="grow">${esc(STOPS[h.name])}: stopping every run…</span><button type="button" class="btn" data-allundo>Undo</button></div>`
    :H.stopAsk?`<div class="btns">${Object.entries(STOPS).map(([k,v])=>`<button type="button" class="btn${k==='stop'?' pri':''}" data-allstopgo="${k}">${v}</button>`).join('')}<button type="button" class="btn" data-allstop>Cancel</button></div>`
    :gone.length?`<div class="row" role="status"><span class="grow small">${gone.length} run${gone.length===1?'':'s'} stop once running tasks finish</span><button type="button" class="btn" data-allundo>Undo</button></div>`:'';
  return card(top+wk+ask,'allbar',`data-k="allbar" data-v="${h?'held':H.stopAsk?'ask':''}${H.pauseAll?' at':''}"`);
}
/* --- F699: All projects' extras: the account's week as one meter with 'Pause all at 90%' (Home pauses every run up,
   once that week); pinned projects on top and quiet ones folded under Others; 'Landed N today · M failed' opening
   the list across projects */
function weekMeter(){const u=H.usage;if(!u||typeof u.pct!=='number')return '';const at=H.pauseAt||90;
  return `${meterHTML({name:'Week',pct:u.pct,said:u.pct+'%'})}<label class="row small pauseat"><input type="checkbox" data-pauseat${H.pauseAll?' checked':''}><span class="grow">Pause all at ${at}%</span></label>`}
const projectPinned=p=>(H.pinned||[]).includes(p.key);
const projectToday=p=>p.today||{landed:[],failed:[]};
/* quiet: no run up, nothing waiting, not stuck, nothing landed or failed today */
const projectQuiet=p=>projectGroup(p)==='off'&&!(p.needs||(p.asks||[]).length)&&!p.stuck&&!p.starting&&!projectToday(p).landed.length&&!projectToday(p).failed.length&&!(p.landed_n||0);
function othersHTML(l){if(!l.length)return '';const open=!!H.othersOpen;
  return `<div class="sec"><button class="fold secfold" data-pothers aria-expanded="${open}">Others · ${l.length}<span class="chev">${I.chev}</span></button><span class="ln"></span></div>${open?foldIn('others',l.map(projectCard).join('')):''}`}
const pinBtn=p=>{const on=projectPinned(p), w=`${on?'Unpin':'Pin'} ${p.name||p.key}`;return `<button type="button" class="icon ppin${on?' on':''}" data-ppin="${esc(p.key)}" aria-pressed="${on}" aria-label="${esc(w)}" title="${on?'Unpin':'Pin to top'}">${I.pin}</button>`};
function todayHTML(ps){
  const all=ps.flatMap(p=>[...projectToday(p).landed.map(t=>({...t,p,ok:1})),...projectToday(p).failed.map(t=>({...t,p,ok:0}))]);
  if(!all.length)return '';const n=all.filter(t=>t.ok).length, m=all.length-n, open=!!H.todayOpen;
  const head=`<button type="button" class="fold" data-ptoday aria-expanded="${open}"><span class="grow">Landed ${n} today${m?` · <span class="v-bad">${m} failed</span>`:''}</span><span class="chev">${I.chev}</span></button>`;
  const rows=open?foldIn('today',all.sort((a,b)=>a.ok-b.ok).map(t=>`<a class="lrow" href="${esc(projectLink(HB,t.p.key,T)+'#home')}" data-k="today:${esc(t.p.key)}:${esc(t.id)}"><span class="grow ell">${t.ok?'':'<span class="v-bad">Failed</span> · '}${esc(t.title)}</span><span class="small">${esc(t.p.name||t.p.key)} · ${esc(t.id)}</span></a>`).join('')):'';
  return card(head+rows,'today',`data-k="today" data-v="${n}/${m}${open?' open':''}"`);
}
function pinSet(key,on){H.pinned=(H.pinned||[]).filter(k=>k!==key).concat(on?[key]:[]);render(true);homePost('pin',{project:key,on}).then(d=>{if(!d.ok)toast(d.out||'The pin was not saved',true)})}
if(typeof document!=='undefined'){document.addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('[data-ppin],[data-pothers],[data-ptoday]');if(!x)return;e.stopImmediatePropagation();
  const d=x.dataset;if(d.ppin)pinSet(d.ppin,!(H.pinned||[]).includes(d.ppin));else if('pothers' in d)H.othersOpen=!H.othersOpen;else H.todayOpen=!H.todayOpen;render(true)});
  document.addEventListener('change',e=>{const x=e.target;if(!x||!x.matches||!x.matches('[data-pauseat]'))return;e.stopImmediatePropagation();H.pauseAll=x.checked;
    homePost('pause-at',{on:x.checked}).then(d=>{if(!d.ok)toast(d.out||'Not saved',true)});render(true)})}
function allDo(name){for(const p of projectsNow())if((p.state||'off')!=='off'&&!(name==='pause'&&p.paused)&&!(name==='resume'&&!p.paused)&&!(name==='stop'&&p.stopping))homeAct(p.key,name,'',`${name==='stop_now'?'Stop now':name==='stop'?'Stop':name==='pause'?'Pause':'Go on'}: ${p.name||p.key}`)}
function allStop(name){H.stopAsk=false;const h={name};h.timer=setTimeout(()=>{if(H.stopHeld!==h)return;H.stopHeld=null;allDo(name);render(true)},QUESTION_HOLD);H.stopHeld=h;render(true)}
if(typeof document!=='undefined')document.addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('[data-allact],[data-allstop],[data-allstopgo],[data-allundo]');if(!x)return;e.stopImmediatePropagation();
  const d=x.dataset;if(d.allact)allDo(d.allact);else if(d.allstopgo)allStop(d.allstopgo);else if('allundo' in d){if(H.stopHeld){clearTimeout(H.stopHeld.timer);H.stopHeld=null}else for(const p of projectsNow())if(p.stopping&&(p.state||'off')!=='off')homeAct(p.key,'stop_undo','',`Take back the stop: ${p.name||p.key}`)}else H.stopAsk=!H.stopAsk;
  render(true)});
function projectsHTML(){
  if(HOME_PAGE&&!atAll())return offHTML();
  if(H.tab==='devices')return devOn()?devHTML():devicesHTML();
  const ps=projectsNow(), asks=projectAsks(ps), total=homeNeeds()-snoozedNeeds(ps)+H.alerts.length;
  const alerts=H.alerts.map(a=>card(`<div class="row"><div class="who">${I.alert}</div><div class="grow">${esc(a.what)}</div>${a.clean?`<button class="btn acc" data-devopen="${esc(a.device)}">Clean</button>`:''}</div>`,'need')).join('')+(typeof devAdviceCard==='function'?(H.devices||[]).map(devAdviceCard).join(''):'');  // F885
  const seen=askSeen(asks), all=byNeeds(ps).filter(p=>(p.asks||[]).length&&!projectSnoozed(p)).sort((x,y)=>(y.needs||0)-(x.needs||0)).map(p=>projectNeedCard(p,seen)).join('');
  const needs=`<div class="sec">Needs you${total?` · <span data-k="n:sec" data-roll data-v="${total}">${total}</span>`:''}<span class="ln"></span>${taskBtn()}</div>${taskForm(ps)}${alerts}${all}${total?'':emptyCard('Nothing needs you.')}${snoozedHTML(ps)}`;  // F700
  const pins=byNeeds(ps).filter(projectPinned), quiet=byNeeds(ps).filter(p=>!projectPinned(p)&&projectQuiet(p)), rest=p=>!projectPinned(p)&&!projectQuiet(p);
  const groups=(pins.length?`<div class="sec">Pinned<span class="ln"></span></div>${pins.map(projectCard).join('')}`:'')+PGROUPS.map(([g,label])=>{const l=byNeeds(ps).filter(p=>rest(p)&&projectGroup(p)===g);return l.length?`<div class="sec">${label}<span class="ln"></span></div>${l.map(projectCard).join('')}`:''}).join('')+othersHTML(quiet);
  const stuck=ps.filter(p=>p.stuck).map(stuckCard).join('');
  return `<div class="col">${homeErr()}${H.projects===null?(H.err?'':emptyCard('Loading…')):stuck+allBar(ps)+todayHTML(ps)+needs+(ps.length?groups+bootHTML(ps)+(typeof spareHTML==='function'?spareHTML(ps):''):exampleOffer({busy:EX.busy,err:esc(EX.err)}))}</div>`;
}
/* --- F728: this device's start: each project's restart policy (Docker's no / always / unless-stopped), folded */
const BOOT=[['unless-stopped','If it was up'],['always','Always'],['no','Never']];
function bootHTML(ps){const open=!!H.bootOpen;
  const head=`<div class="sec"><button class="fold secfold" data-pboot aria-expanded="${open}">Start when this device starts<span class="chev">${I.chev}</span></button><span class="ln"></span></div>`;
  const rows=`<div class="small">If it was up: starts again a run the device took down, not one you stopped. One not started opens look-only.</div>`+ps.map(p=>{const v=(H.restart||{})[p.key]||'unless-stopped';
    return `<div class="row" data-k="boot:${esc(p.key)}"><span class="grow">${esc(p.name||p.key)}</span><select class="fld" data-pbootset="${esc(p.key)}" aria-label="Start ${esc(p.name||p.key)} when this device starts">${BOOT.map(([k,w])=>`<option value="${k}"${k===v?' selected':''}>${w}</option>`).join('')}</select></div>`}).join('');
  return head+(open?`<div class="foldin" data-k="fold:boot">${card(rows,'boot','data-k="boot"')}</div>`:'')}
if(typeof document!=='undefined'){document.addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('[data-pboot]');if(!x)return;e.stopImmediatePropagation();H.bootOpen=!H.bootOpen;render(true)});
  document.addEventListener('change',e=>{const x=e.target;if(!x||!x.matches||!x.matches('[data-pbootset]'))return;const key=(x.dataset||{}).pbootset;if(!key)return;e.stopImmediatePropagation();
    H.restart={...(H.restart||{}),[key]:x.value};homePost('restart-policy',{project:key,policy:x.value}).then(d=>{if(!d.ok)toast(d.out||'Not saved',true)});render(true)})}
/* --- F700: All projects' extras 6-8: '+ Task' beside Needs you adds a task to a project picked there, without opening
   it (Home's 'task' action, `plan add KIND TEXT`); a project whose release is ready to start (its first open task is
   the release) says 'Release ready' on its card, and when its run is off or paused, its button starts it (Start run,
   Go on); Snooze takes a project's Needs you off the list for a day (kept on Home), with Wake to bring it back */
const TASK_KINDS=[['F','Feature'],['B','Bug'],['D','Docs'],['C','Cleanup'],['T','Tests'],['R','Research']];
const projectSnoozed=p=>(H.snoozed||{})[p.key]*1000>Date.now();
const snoozedNeeds=ps=>ps.filter(projectSnoozed).reduce((n,p)=>n+(p.needs||0),0);
const snoozeBtn=p=>`<button type="button" class="btn" data-psnooze="${esc(p.key)}" title="Off this list for a day">Snooze</button>`;
function snoozedHTML(ps){const l=ps.filter(p=>projectSnoozed(p)&&(p.needs||(p.asks||[]).length));if(!l.length)return '';
  return card(l.map(p=>`<div class="row" data-k="snoozed:${esc(p.key)}"><span class="grow small">${esc(p.name||p.key)} · ${p.needs||(p.asks||[]).length} waiting, snoozed until tomorrow</span><button type="button" class="btn" data-pwake="${esc(p.key)}">Wake</button></div>`).join(''),'snoozed','data-k="snoozed"')}
function snoozeSet(key,on){const n={...(H.snoozed||{})};if(on)n[key]=Date.now()/1000+86400;else delete n[key];H.snoozed=n;render(true);
  homePost('snooze',{project:key,on}).then(d=>{if(!d.ok)toast(d.out||'The snooze was not saved',true)})}
const releaseLine=p=>p.release?`<div class="small" data-k="rel:${esc(p.key)}"><span class="v-ok">Release ready</span> · ${esc(p.release)}</div>`:'';
/* a ready release starts once its run is up and going: the button is that run's Start or Go on */
function releaseBtn(p){if(!p.release)return '';const off=(p.state||'off')==='off';if(!off&&!p.paused)return '';
  return `<button class="btn pri" data-pact="${off?'start':'resume'}" data-pkey="${esc(p.key)}" title="${off?'Start its run':'Go on'}: the release starts">Release</button>`}
const taskBtn=()=>`<button type="button" class="btn" data-ptask aria-expanded="${!!H.taskOpen}">+ Task</button>`;
function taskForm(ps){if(!H.taskOpen||!ps.length)return '';const key=H.taskKey&&ps.some(p=>p.key===H.taskKey)?H.taskKey:ps[0].key, kind=H.taskKind||'F';
  const sel=(n,l,v)=>`<select class="fld" data-ptaskf="${n}" aria-label="${n==='key'?'Project':'Kind'}">${l.map(([k,w])=>`<option value="${esc(k)}"${k===v?' selected':''}>${esc(w)}</option>`).join('')}</select>`;
  return card(`<div class="row">${sel('key',ps.map(p=>[p.key,p.name||p.key]),key)}${sel('kind',TASK_KINDS,kind)}</div><textarea class="fld" data-ptaskf="text" rows="2" placeholder="What to do" aria-label="What to do">${esc(H.taskText||'')}</textarea><div class="btns"><button type="button" class="btn pri" data-ptaskgo${String(H.taskText||'').trim()?'':' disabled'}>Add</button><button type="button" class="btn" data-ptask>Cancel</button></div>`,'ptask','data-k="ptask"')}
function taskAdd(){const ps=projectsNow(), text=String(H.taskText||'').trim();if(!text||!ps.length)return;
  const key=H.taskKey&&ps.some(p=>p.key===H.taskKey)?H.taskKey:ps[0].key, p=projectOf(key);
  homeAct(key,'task',`${H.taskKind||'F'} ${text}`,`Add a task to ${p&&p.name||key}`);H.taskText='';H.taskOpen=false;render(true)}
if(typeof document!=='undefined'){document.addEventListener('click',e=>{const x=e.target.closest&&e.target.closest('[data-ptask],[data-ptaskgo],[data-psnooze],[data-pwake]');const d=x&&x.dataset;
  if(!d||!['ptask','ptaskgo','psnooze','pwake'].some(k=>k in d))return;e.stopImmediatePropagation();if(d.psnooze)snoozeSet(d.psnooze,true);else if(d.pwake)snoozeSet(d.pwake,false);else if('ptaskgo' in d)taskAdd();else{H.taskOpen=!H.taskOpen;render(true)}});
  const field=e=>{const x=e.target, n=x&&x.dataset&&x.dataset.ptaskf;if(!n)return false;e.stopImmediatePropagation();
    if(n==='key')H.taskKey=x.value;else if(n==='kind')H.taskKind=x.value;else H.taskText=x.value;return true};
  /* typing keeps the words (no redraw under the cursor); a pick redraws */
  for(const n of ['input','change'])document.addEventListener(n,e=>{if(!field(e))return;if(e.type==='change'&&e.target.dataset.ptaskf!=='text')render(true);
    else{const b=document.querySelector('[data-ptaskgo]');if(b)b.disabled=!String(H.taskText||'').trim()}})}
/* F727: look-only: opening a stopped project starts its page-only process (no slot, no task), and this page turns into
   its app once that answers; Start work is the one button that starts the run */
function startWorkBtn(p){const b=projectMain(p);if(!b||b.open)return mainBtn(p);
  return `<button class="btn${b.busy?' busy':' pri'}" ${b.busy?'disabled':''} data-pact="start" data-pkey="${esc(p.key)}">${b.busy?b.label:'Start work'}</button>`}
/* a project with no run up, on its own page: what it has, and Start work; it turns into its app once up */
function offHTML(){
  const p=projectOf(HKEY), asks=p?projectAsks([p]):[], qs=p&&p.queue||[];
  if(!p)return `<div class="col">${homeErr()||emptyCard(H.projects===null?'Loading…':'Runner Home does not list this project.')}</div>`;
  const up=p.state&&p.state!=='off', more=(p.left||0)-qs.length;
  const said=up?'Its run is up and its page is on its way.':p.starting?'Starting its run. This page turns into its app once it is up.':'No run is up. Its page opens here to look around, chat and answer; nothing starts until you press Start work.';
  return `<div class="col">${homeErr()}${card(`<div class="row"><div class="grow"><b>${esc(p.name||p.key)}</b><div class="small">${p.starting?'<span class="livedot"></span> ':''}${said}</div></div>${up?'':startWorkBtn(p)}${dotsBtn(p)}</div>${projectWarn(p)}${landedLine(p)}${hobOf(p.key)}`,'pcard',`data-k="proj:${esc(p.key)}" data-v="${esc(projectState(p))}"`)}
    <div class="sec">Needs you${p.needs?` · <span data-k="n:sec" data-roll data-v="${p.needs}">${p.needs}</span>`:''}<span class="ln"></span></div>${asks.length?asks.map(a=>card(`<b class="ell2">${esc(a.what)}</b><div class="small">${esc(a.id)}${a.id?' · ':''}answer it on its page, no run needed</div>`,'need',`data-k="ask:${esc(a.key)}:${esc(a.id||a.what)}"`)).join(''):emptyCard('Nothing needs you.')}
    <div class="sec">Queue${p.left?` · <span data-k="n:queue" data-roll data-v="${p.left}">${p.left}</span>`:''}<span class="ln"></span></div>${qs.length?card(qs.map(q=>`<div class="lrow" data-k="pq:${esc(q.id)}"><span>${esc(q.title)}</span><span class="small">${esc(q.id)}</span></div>`).join(''),'','data-k="pq"')+(more>0?`<div class="small">and ${more} more</div>`:''):emptyCard(p.left?'Nothing in it can start by itself.':'The queue is empty.')}</div>`;
}
/* its run came up: the page is its app now, at the same address. Not while something is open on it */
function turnIntoApp(){
  const p=HOME_PAGE&&HKEY&&!atAll()&&projectOf(HKEY);
  if(!p||!p.page||S.sheet||Date.now()-Number(tabStore.get('ar-turned'))<8000)return;
  tabStore.set('ar-turned',String(Date.now()));location.reload();
}
const PCACHE='ar-projects'+(/\/lab\/x\//.test(location.pathname)?':lab':'');  // B1197: the lab (same origin) keeps its example projects apart
function projectsKept(){let o;try{o=JSON.parse(store.get(PCACHE)||'null')}catch(e){}
  if(HB&&o&&Array.isArray(o.projects)){H.projects=o.projects.filter(p=>p&&typeof p.key==='string');H.machine=String(o.machine||'')}}
async function loadProjects(){
  if(!HB||H.busy)return;H.busy=true;const turn=H.turn;
  try{const d=await (await fetch(tq(HB+'projects'))).json();
    if(d.ok){if(HOME_PAGE){S.snap.page=d.page;S.snap.restart_needed=d.restart_needed}  // F149
      H.err='';H.login=d.claude_login||'';  // F126a
      H.usage=d.usage||null;H.pauseAll=!!d.pause_all_at;H.pauseAt=d.pause_at||90;H.pinned=d.pinned||[];H.snoozed=d.snoozed||{};H.restart=d.restart||{};H.offLimits=d.off_limits||[];H.spare=d.spare||null;  // F699, F700, F728, F854
      if(turn===H.turn){H.projects=d.projects||[];H.machine=d.machine||'';store.set(PCACHE,JSON.stringify({projects:H.projects,machine:H.machine}))
        for(const p of H.projects)if((p.state||'off')!=='off')delete H.begun[p.key]}
      if(HOME_PAGE)document.title=HKEY?pageTitle((projectOf(HKEY)||{}).name||HKEY):(H.machine?H.machine+' · ':'')+'Runner Home'}else H.err=d.out||'The projects could not be read.'}
  catch(e){H.err=`Could not reach Runner Home: ${plainErr(e)}`}
  H.busy=false;render();S.live=S.live||HOME_PAGE;turnIntoApp();
  if(turn!==H.turn)loadProjects();  // an action settled meanwhile
}
async function loadDevices(){
  if(!HB)return;
  try{const d=await (await fetch(tq(HB+'devices'))).json();if(d.ok){H.devices=d.devices||[];H.alerts=d.needs||[]}}catch(e){}
  render();
}
async function homePost(path,body){
  let d;
  try{d=await (await fetch(tq(HB+path),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})).json()}
  catch(e){d={ok:false,out:`Could not reach Runner Home: ${plainErr(e)}`}}
  H.turn++;loadProjects();return d;
}
async function addProject(){
  const path=String(S.f.padd||'').trim();if(!path)return;
  H.said='';H.adding=true;render(true);
  const d=await homePost('add',{path});H.adding=false;
  if(d.ok){delete S.f.padd;if(S.sheet==='addproject')closeSheet();toast(d.out||'Added')}else{H.said=d.out||'It was not added';render(true)}
}
/* F118: a chat row: its delete button, dimmed with Undo in that spot once deleted; the Delete N bar */
/* --- B832: a live chat's DECIDE question under Home's Needs you, at once, before the run files it (snapshot `chat_needs`).
   An option waits out QUESTION_HOLD with Undo, then goes to the chat as the question card sends it; typed words go as a
   message; Chat opens the chat. CN.held: question key (chat and id) -> {id, name, timer}; CN.sent: question key -> {cid, out (when it left the
   outbox)}: kept off while its message is in the outbox and QUESTION_LAND after, by when the snapshot knows; one that failed
   there is back at once */
const CN={held:new Map(),sent:new Map(),drop:new Map()};  // FEATURE1: drop: key -> cid of the drop sent with the card's ✕ (one that failed in the outbox brings it back)
const chatNeedKey=c=>c.chat+' '+c.id;
function chatNeedOff(s){
  const it=(S.ob||[]).find(x=>x.cid===s.cid);if(it)return it.state!=='failed';
  s.out=s.out||Date.now();return Date.now()-s.out<QUESTION_LAND;
}
function chatNeedsShown(){
  const all=(S.snap&&S.snap.chat_needs)||[], keys=new Set(all.map(chatNeedKey));
  for(const k of CN.sent.keys())if(!keys.has(k))CN.sent.delete(k);
  return all.filter(c=>{if(CN.drop.has(chatNeedKey(c))){const cid=CN.drop.get(chatNeedKey(c)), it=(S.ob||[]).find(x=>x.cid===cid);if(!(it&&it.state==='failed'))return false;CN.drop.delete(chatNeedKey(c))}const s=CN.sent.get(chatNeedKey(c));return !(s&&chatNeedOff(s))});
}
function chatNeedCard(c){
  const k=chatNeedKey(c), h=CN.held.get(k), held=!!h, f='cnsay:'+k;
  const top=`<div class="row"><div class="grow"><b class="ell2">${esc(c.question)}</b>${c.context?`<div class="small cnctx">${esc(c.context)}</div>`:''}<div class="small">${esc(c.title)}${c.at?` · ${esc(agoWords(c.at*1000,' ago'))}`:''}</div></div><button class="btn" data-thread="${esc(c.chat)}">Chat</button><button type="button" class="icon" data-cndrop="${esc(c.chat)}" data-cnid="${esc(c.id)}" aria-label="Dismiss question" title="Dismiss question">✕</button></div>`;
  const body=held?`<div class="row" role="status"><span class="grow">Sending “${esc(h.name)}”</span><button type="button" class="btn" data-cnundo="${esc(c.chat)}" data-cnid="${esc(c.id)}">Undo</button></div>`
    :`${c.options.length?`<div class="btns">${c.options.map((o,i)=>`<button type="button" class="btn${o.rec?' pri':''}" data-cnpick="${i}" data-cnchat="${esc(c.chat)}" data-cnid="${esc(c.id)}">${esc(questionLabel(o))}</button>`).join('')}</div>`:''}<form class="row" data-cnform="${esc(c.chat)}" data-cnid="${esc(c.id)}"><input class="fld grow" data-f="${esc(f)}" value="${esc(S.f[f]||'')}" placeholder="Answer in your words" aria-label="Answer in your words" enterkeyhint="send"><button class="btn">Send</button></form>`;
  return card(top+chatNeedConcept(c,k)+body,'need',`data-k="chatneed:${esc(k)}" data-v="${held?'held':''}"`);
}
/* F805: a question about a concept (its id as '(K53)', or its /concept/ link) shows 'Open concept' and a preview that
   expands in the card (CN.prev: question keys whose preview is open), so its options can be judged right there */
CN.prev=new Set();
function chatNeedConceptId(c){const t=String(c.question||'')+' '+(c.options||[]).map(o=>o.name||'').join(' '), m=t.match(/\/concept\/([A-Za-z0-9_-]+)/)||t.match(/\b(K\d+[a-z]?)\b/);return m?m[1]:''}
function chatNeedConcept(c,k){const id=chatNeedConceptId(c);if(!id)return '';const u=tq('concept/'+encodeURIComponent(id)), on=CN.prev.has(k);
  return `<div class="row"><a class="btn" href="${esc(u)}" target="_blank" rel="noopener" data-cnconcept="${esc(id)}">Open concept</a><button type="button" class="btn" data-cnprev="${esc(k)}" aria-expanded="${on}">${on?'Hide preview':'Preview'}</button></div>${on?`<iframe class="cnprev" src="${esc(u)}" title="Concept ${esc(id)}" loading="lazy" style="width:100%;height:60vh;border:0;border-radius:8px"></iframe>`:''}`}
function chatNeedSend(n,text,say){
  const it=outbox('chat_to',{text,to:n},{text,key:n,say:`To ${threadTitle(n)}: ${text}`});
  CN.sent.set(say,{cid:it&&it.cid,out:0});
}
function chatNeedPick(n,id,i){
  const c=chatNeedsShown().find(x=>x.chat===n&&x.id===id), o=c&&c.options[i], k=c&&chatNeedKey(c);if(!o||CN.held.has(k))return;
  const h={id,name:o.name};h.timer=setTimeout(()=>{if(CN.held.get(k)!==h)return;CN.held.delete(k);chatNeedSend(n,h.name,k);render(true)},QUESTION_HOLD);
  CN.held.set(k,h);render(true);
}
/* FEATURE1: the card's ✕ drops the question: gone at once here, and kept as dropped by the run (`chat_question.drop_need`) */
function chatNeedDrop(n,id){const it=outbox('chat_need_drop',{chat:n,id},{say:'Question dismissed'});CN.drop.set(n+' '+id,it&&it.cid);render(true)}
function chatNeedUndo(n,id){const k=n+' '+id, h=CN.held.get(k);if(!h)return;clearTimeout(h.timer);CN.held.delete(k);render(true)}
const chatNeedOn=(k,f)=>document.addEventListener(k,f);  // before 183-click.js's, so it can stop them
chatNeedOn('click',e=>{const p=e.target.closest('[data-cnprev]');if(!p)return;e.stopImmediatePropagation();const k=p.dataset.cnprev;CN.prev.has(k)?CN.prev.delete(k):CN.prev.add(k);render(true)});
chatNeedOn('click',e=>{const x=e.target.closest('[data-cnpick],[data-cnundo],[data-cndrop]');if(!x)return;e.stopImmediatePropagation();
  if(x.dataset.cndrop)chatNeedDrop(x.dataset.cndrop,x.dataset.cnid);else if(x.dataset.cnundo)chatNeedUndo(x.dataset.cnundo,x.dataset.cnid);else chatNeedPick(x.dataset.cnchat,x.dataset.cnid,+x.dataset.cnpick)});
chatNeedOn('submit',e=>{const n=e.target.dataset&&e.target.dataset.cnform;if(!n)return;e.preventDefault();e.stopImmediatePropagation();
  const id=e.target.dataset.cnid, f='cnsay:'+n+' '+id, text=String(S.f[f]||'').trim(), c=chatNeedsShown().find(x=>x.chat===n&&x.id===id);if(!text||!c)return;
  delete S.f[f];chatNeedSend(n,text,chatNeedKey(c));render(true)});
/* F197b3: a concept's details popup opened (from Home's Needs you card or its Concepts row): New and Updated clear here at
   once and, quietly, for every device; a failure only leaves the badge for the next snapshot */
function conceptOpened(id){const a=conceptSeen(id,S.snap.concepts);if(!a)return;
  for(const c of S.snap.concepts||[])if((c.concept||c.id)===a.concept){c.news='';c.news_words=''}
  fetch(tq('act'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'concept_opened',args:a})}).catch(()=>{})}
