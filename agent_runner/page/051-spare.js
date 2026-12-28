/* F843: Use spare limit for every project on this device (Off / Near the weekly reset / Now), saved in the device file;
   a project with its own runner.local.toml value says so. Drawn on the overview under Start when this device starts. */
const SPARE=[['off','Off'],['near','Near the weekly reset'],['now','Now']];
const spareWord=k=>(SPARE.find(x=>x[0]===k)||[0,k])[1];
function spareHTML(ps){const sp=H.spare||{device:'off',overrides:{}},o=sp.overrides||{};
  const over=ps.filter(p=>o[p.key]);
  const rows=`<div class="small">Idle runs use leftover usage on one proposal. Saved for this device; a project's own setting wins.</div><div class="row"><span class="grow">Every project</span><select class="fld" data-sparego aria-label="Use spare limit for every project">${SPARE.map(([k,w])=>`<option value="${k}"${k===sp.device?' selected':''}>${w}</option>`).join('')}</select></div>`
    +ps.map(p=>`<div class="row small" data-k="spare:${esc(p.key)}"><span class="grow">${esc(p.name||p.key)}</span><span>${o[p.key]?`${spareWord(o[p.key])} · its own setting`:spareWord(sp.device)}</span></div>`).join('');
  return `<div class="sec">Use spare limit${over.length?` · ${over.length} with its own`:''}<span class="ln"></span></div>${card(rows,'spare','data-k="spare"')}`}
if(typeof document!=='undefined'){document.addEventListener('change',e=>{const x=e.target;if(!x||!x.matches||!x.matches('[data-sparego]'))return;e.stopImmediatePropagation();
  H.spare={...(H.spare||{overrides:{}}),device:x.value};homePost('spare-limit',{choice:x.value}).then(d=>{if(d.ok)H.spare=d.spare;else toast(d.out||'Not saved',true);render(true)});render(true)})}
