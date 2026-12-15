/* The lab's own settings: the lab has no run and no settings files, so the page gives it those that change what a view
   shows, and works out the example snapshot as a run with them would send it. Their words are setting_words.py's */
const LAB_ROWS=[
  {table:'run',key:'slots',type:'number',default:3,group:'basics',name:'Tasks at once',hint:'More is faster, uses more',desc:'How many tasks are worked on together. More finishes sooner and uses your limit faster.'},
  {table:'run',key:'weekly_max',type:'number',unit:'%',default:90,group:'pace',name:'Weekly limit',hint:'New tasks wait above it',desc:'New tasks wait once your 7-day Claude usage passes this. Running tasks finish.'},
  {table:'run',key:'session_max',type:'number',unit:'%',default:90,group:'pace',name:'5-hour limit',hint:'New tasks wait above it',desc:'New tasks wait once your 5-hour Claude usage passes this. Running tasks finish.'},
  {table:'run',key:'releases',type:'switch',default:true,group:'shipping',name:'Manage releases',hint:'Show and queue releases',desc:'Releases are shown, and you can queue one. Off: nothing about releases shows, and none is queued by itself.'},
  {table:'ui',key:'chat_quiet',type:'text',off:true,also:['off'],default:'6h',group:'chats',name:'Gray out a chat after',hint:'Moves down in Chats',desc:'A chat that needs no reply moves to the bottom of Chats after this long. Off: it keeps its place.',words:{'1h':'1 hour','3h':'3 hours','6h':'6 hours','12h':'12 hours','1d':'1 day','false':'Off'}},
  {table:'run',key:'needs_order',type:'choice',choices:['newest','oldest','plan'],default:'newest',group:'inbox',name:'Order of Needs you',hint:'What Needs you shows first',desc:'What you see first in Needs you: the oldest, the newest, or the order of the plan.',words:{oldest:'Oldest first',newest:'Newest first',plan:"The plan's"}}];
const LAB_GROUPS=[['basics','Basics','page','project'],['pace','Pace and cost','page','project'],['shipping','Shipping','page','project'],['chats','Chats','page','project'],['inbox','Inbox','page','project']];
/* what the lab (tools/lab.py) answers: to a read it does not know, and to any action */
const labNo=j=>!!j&&j.ok===false&&/^The lab has no /.test(String(j.out||''));
const labRan=j=>!!j&&/^The lab ran nothing for /.test(String(j.out||''));
const labSnap=s=>!!s&&s.machine==='lab'&&s.example===true;
/* the kept values {'run.slots': 5}, of the settings the lab has */
function labParse(text){
  let j=null;try{j=JSON.parse(text||'null')}catch(e){}
  const o={};for(const r of LAB_ROWS){const id=`${r.table}.${r.key}`;if(j&&typeof j==='object'&&id in j)o[id]=j[id]}
  return o;
}
/* the settings answer, as the run's /settings gives it */
function labSettings(kept){
  const rows=LAB_ROWS.map((r,i)=>{const id=`${r.table}.${r.key}`, has=id in kept;
    return{choices:[],also:[],off:false,words:{},parts:{},unit:'',parent:'',warn:'',...r,home:'project',order:i,applies:'now',has_device:false,has_machine:false,has_project:has,...(has?{project:kept[id]}:{}),value:has?kept[id]:r.default,source:has?'project':'default'}});
  return{ok:true,out:'',lab:true,project:'the lab',device:'the lab',machine:'the lab',groups:LAB_GROUPS,unknown:[],waits:[],providers:[],
    tables:['run','ui'].map(t=>({table:t,keys:rows.filter(r=>r.table===t)}))};
}
/* a Save or an Undo in the lab: the values then, and the answer `settings_save` would give */
function labSaved(kept,changes){
  const now={...kept}, was=[], at=(o,id)=>id in o?{has:true,value:o[id]}:{has:false,value:null};
  for(const c of changes){
    const id=`${c.table}.${c.key}`;if(!LAB_ROWS.some(r=>`${r.table}.${r.key}`===id))continue;
    const had=at(now,id);if(c.unset)delete now[id];else now[id]=c.value;
    if(JSON.stringify(had)!==JSON.stringify(at(now,id)))was.push({table:c.table,key:c.key,side:c.side,was:had,now:at(now,id)});
  }
  return{kept:now,answer:{ok:true,out:'Saved',bad:[],was}};
}
/* the example snapshot as a run with these settings would send it; one that is not the lab's stays as it is */
const LAB_USE=[{name:'session',pct:40},{name:'week',pct:62}], LAB_HOURS={m:1/60,h:1,d:24};
function labShown(s,kept){
  if(!labSnap(s)||!Object.keys(kept).length)return s;
  const o={...s}, v=id=>kept[id];
  if('run.slots' in kept){
    const n=Math.max(1,Number(v('run.slots'))||1), all=s.sessions||[], slot=x=>/^s\d+$/.test(x.name), num=x=>Number(x.name.slice(1));
    const on=all.filter(x=>slot(x)&&num(x)<=n), like=all.find(slot), taken=new Set(all.filter(slot).map(x=>x.task));
    const next=(s.queue||[]).filter(q=>!q.release&&!taken.has(q.id));
    if(like)for(let i=all.filter(slot).length+1;i<=n&&next.length;i++){const q=next.shift();on.push({...like,name:`s${i}`,task:q.id,title:q.title,files:q.files||[],minutes:i,terminal:`./terminal/s${i}`})}
    o.slots=n;o.sessions=[...all.filter(x=>!slot(x)),...on];
  }
  if('run.weekly_max' in kept||'run.session_max' in kept){
    o.usage_max={...s.usage_max,...('run.weekly_max' in kept?{week:v('run.weekly_max')}:{}),...('run.session_max' in kept?{session:v('run.session_max')}:{})};
    o.usage=(s.usage||[]).length?s.usage:LAB_USE;
    const over=o.usage.find(u=>u.pct>=(o.usage_max[u.name]||Infinity));
    o.usage_held=over?`New tasks wait: ${over.name==='week'?'weekly':'5-hour'} usage is ${over.pct}%, the limit is ${o.usage_max[over.name]}%`:'';
  }
  if(v('run.releases')===false)Object.assign(o,{manage_releases:false,releases:[],release_acts:[],release:'',release_said:''});
  if('ui.chat_quiet' in kept){const m=/^(\d+)([mhd])$/.exec(String(v('ui.chat_quiet')));o.chat_quiet=m?Number(m[1])*LAB_HOURS[m[2]]*3600:0}
  if('run.needs_order' in kept){
    const how=v('run.needs_order'), age=x=>{const m=/^(\d+)([mhd])/.exec(String(x.age||''));return m?Number(m[1])*LAB_HOURS[m[2]]:0}, id=x=>Number(String(x.id).replace(/\D+/g,''))||0;
    o.needs=[...(s.needs||[])].sort((a,b)=>how==='oldest'?age(b)-age(a):how==='plan'?id(a)-id(b):age(a)-age(b));
  }
  return o;
}
