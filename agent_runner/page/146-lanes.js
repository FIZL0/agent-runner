/* F773: the main-has-moved notice (branch_notice.html, the snapshot's `lanes`) in each branch's own section of Tasks:
   one section per lane branch main has moved past, titled by the branch. Its buttons file a bring-in task
   (`lane_bring_in`); Pick commits opens a checklist of main's commits first. LN.pick: the lane whose checklist is open,
   LN.busy: the lane whose task is being filed */
const LN={pick:'',busy:''};
function laneRows(){return S.snap.lanes||[]}
function lanePickHTML(r){
  const lane=esc(r.lane), busy=LN.busy===r.lane?' busy':'';
  const items=(r.commits||[]).map(c=>`<label class="row" style="gap:8px;overflow-wrap:anywhere"><input type="checkbox" data-lanesha="${esc(c.sha)}"><code>${esc(String(c.sha).slice(0,7))}</code> <span class="grow">${esc(c.subject)}</span></label>`).join('');
  return `<div class="lanepick" data-lanepick="${lane}" style="display:grid;gap:6px;margin-top:8px">${items}<div class="btns"><button class="btn acc${busy}" data-lanebring="${lane}" data-way="picked">Bring in picked</button><button class="btn" data-lanebring="${lane}" data-way="close">Cancel</button></div></div>`;
}
function laneSection(r){if(typeof WORK_OPEN==='object')WORK_OPEN['lane-'+r.lane]=true;  // open until the person folds it
  return ['lane-'+r.lane,'Branch '+r.lane,(r.commits||[]).length,`<div data-k="lane:${esc(r.lane)}">${r.html}${LN.pick===r.lane?lanePickHTML(r):''}</div>`]}
async function laneBring(lane,way,shas){
  LN.busy=lane;render(true);
  const j=await act('lane_bring_in',{lane,way,shas});
  LN.busy='';if(j&&j.ok)LN.pick='';render(true);
  if(j&&j.ok)toast(`Filed a task to bring ${S.snap.lanes.find(r=>r.lane===lane)?.main||'main'} into ${lane}`);
}
document.addEventListener('click',e=>{
  const b=e.target.closest('.branch-notice [data-way], [data-lanebring]');if(!b||LN.busy)return;
  const lane=b.dataset.branch||b.dataset.lanebring, way=b.dataset.way, r=laneRows().find(x=>x.lane===lane);if(!r)return;
  if(way==='pick'){LN.pick=LN.pick===lane?'':lane;render(true);return}
  if(way==='close'){LN.pick='';render(true);return}
  if(way==='one')return laneBring(lane,'one',[r.commits[r.commits.length-1].sha]);  // the oldest: main's order
  if(way==='all')return laneBring(lane,'all',[]);
  if(way==='picked'){
    const on=new Set([...document.querySelectorAll(`[data-lanepick="${CSS.escape(lane)}"] [data-lanesha]:checked`)].map(i=>i.dataset.lanesha));
    if(!on.size){toast('Pick a commit first',true);return}
    return laneBring(lane,'pick',r.commits.map(c=>c.sha).filter(s=>on.has(s)).reverse());  // oldest first
  }
});
