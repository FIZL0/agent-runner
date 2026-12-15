/* --- F710: the Tools page's Links: the addresses this run page opens on (GET page-links: Tailscale https, the local
   network, this machine), each with Copy, and Runner Home's link when it is installed ----------------------------- */
const PLINKS={d:null,loading:false};
async function plinksLoad(){
  if(PLINKS.loading)return;PLINKS.loading=true;
  try{const r=await fetch(tq('page-links'));PLINKS.d=await r.json();if(typeof labNo==='function'&&labNo(PLINKS.d))PLINKS.d=LAB_LINKS}catch(e){PLINKS.d={links:[]}}
  PLINKS.loading=false;render(true);
}
function linksHTML(){
  if(PLINKS.d===null&&!PLINKS.loading)setTimeout(plinksLoad,0);
  const ls=((PLINKS.d||{}).links||[]).slice(), home=typeof homeHref==='function'?homeHref(typeof HB!=='undefined'?HB:'',T,(S.snap||{}).home,location):'';
  if(home)ls.push({label:'Runner Home',url:home,home:true});
  if(!ls.length)return launchHTML();
  return card(toolRow(toolHead('page:links','<b>Links</b>','Addresses that open this page'))+(toolOpen('page:links')?`<div class="foldin toolin" data-k="fold:tool:page:links">${ls.map((l,i)=>`<div class="row toolrow" data-k="plink:${i}"><div class="grow">${esc(l.label)}<div class="small tooltext" data-plinkurl="${i}">${esc(l.url)}</div></div><button class="btn" data-plinkcopy="${i}">Copy</button>${l.home?`<a class="btn" href="${esc(l.url)}" target="_blank" rel="noopener">Open</a>`:''}</div>`).join('')}</div>`:''),'','data-k="plinks"')+launchHTML();
}
/* F771: Launch: a command per way to start agent-runner (released, main checkout, each task branch's worktree), with
   the Links' Copy button (its keys are 'l<i>', the links' are '<i>') */
function launchHTML(){
  const ls=(PLINKS.d||{}).launches||[];
  if(!ls.length)return '';
  return card(toolRow(toolHead('page:launch','<b>Launch</b>','Commands that start agent-runner'))+(toolOpen('page:launch')?`<div class="foldin toolin" data-k="fold:tool:page:launch"><div class="small">Run one in your project's folder to start that version.</div>${ls.map((l,i)=>`<div class="row toolrow" data-k="plaunch:${i}"><div class="grow">${esc(l.label)}<div class="small tooltext" data-plinkurl="l${i}">${esc(l.cmd)}</div></div><button class="btn" data-plinkcopy="l${i}">Copy</button>${runBtn(l.cmd)}</div>`).join('')}</div>`:''),'','data-k="plaunches"');
}
/* its own listener, written unlike the main one (183-click.js), which tests find by its first line */
document.addEventListener('click',async function plinkCopy(e){
  const x=e.target.closest&&e.target.closest('[data-plinkcopy]');if(!x)return;
  const el=document.querySelector(`[data-plinkurl="${x.dataset.plinkcopy}"]`);if(!el)return;
  try{await navigator.clipboard.writeText(el.textContent);toast(x.dataset.plinkcopy[0]==='l'?'Command copied':'Link copied')}
  catch(err){const r=document.createRange();r.selectNodeContents(el);const g=getSelection();g.removeAllRanges();g.addRange(r);toast('Selected: copy it with your own Copy')}
});
