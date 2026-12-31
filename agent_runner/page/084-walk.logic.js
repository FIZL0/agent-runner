/* F194b, F194c: the walkthrough's steps in order, and their words: the one list for the page (walkStep) and the terminal
   UI (walk.py reads the JSON below, so keep it plain JSON). page…: only on the page. keys…: only in the terminal UI */
const WALK_STEPS=
[
 {"id": "queue", "title": "The queue",
  "text": "Each task names the files it changes. Tasks that share no files run side by side, one agent each. A task can also wait for another one to land first.",
  "keys": "It is Queue [3]; Enter there opens a task."},
 {"id": "start", "title": "Start run",
  "up": "The run is up. Its agents work on the queue, on your own Claude usage. A run starts only when you start it. Stop lets the running tasks finish, then ends the run. This page stays.",
  "off": "Start run sets agents to work on the queue, on your own Claude usage. Nothing starts until you press it.",
  "keysUp": "Stop is S on Status [1].",
  "keysOff": "It is T on Status [1]."},
 {"id": "session", "title": "A session",
  "text": "Each task has an agent session of its own.",
  "pageWorking": "Open one to watch it work and to write to it.",
  "pageIdle": "It shows under Now on Work while it works, and opening it lets you watch it and write to it.",
  "keysWorking": "Select one in Sessions [2] to watch it work; Enter goes into it to write to it, and Ctrl-h comes back.",
  "keysIdle": "It lists in Sessions [2] while it works. Select it there to watch it; Enter goes into it to write to it, and Ctrl-h comes back.",
  "noRun": "Start the run to see one."},
 {"id": "needs", "title": "Needs you",
  "text": "What only you can decide or check waits here, and the rest of the run goes on.",
  "some": "An answer sends its task back to the queue.",
  "pageOff": "You can answer it on the project's page with no run up; nothing starts until you press Start work.",
  "none": "Nothing does right now.",
  "keys": "It is Needs you [4]; Enter there opens one, with a key for each answer."},
 {"id": "land", "title": "A merge landing",
  "text": "A finished task is merged and its tests run. It lands on main only when they pass.",
  "page": "Then it is listed under Landed on Work.",
  "none": "Nothing has landed yet.",
  "keys": "The log on Status [1] says so.",
  "noRun": "Start the run to see one."},
 {"id": "chat", "title": "Talk to a control session",
  "text": "Write in your own words: ask how it goes, add a task, change one.",
  "page": "Each message here opens a chat with a control session, which knows the run and uses your own Claude usage.",
  "pageOff": "The message box is on the project's page, with no run up too.",
  "keys": "c starts a chat with a control session, which knows the run and uses your own Claude usage. It lists in Sessions [2]."},
 {"id": "own", "title": "Your own project",
  "text": "That is how a run goes.",
  "pageHome": "Add the folder of a git project of yours, and its queue and its run get a page like this one.",
  "setup": "For a project of yours, run agent-runner setup in its folder, in a terminal."}
]
;
/* F628 (concept K36 option A): the example project's played-back run, plain JSON (walk.py reads it too). Start run on the
   example plays it back: no agent starts and no usage is spent. t: seconds from the start; an event of a task after its
   ask, "after": "answer", is t seconds after the person answers it. The tasks are the example project's own */
const WALK_PLAY=
{"tasks": {"F3": "farewell(name, lang) in a module of its own", "F4": "daypart(hour): Good morning, afternoon or evening"},
 "events": [
  {"t": 1, "task": "F3", "do": "work", "line": "reading words.py and the task's brief"},
  {"t": 3, "task": "F4", "do": "work", "line": "reading greet.py and the task's brief"},
  {"t": 10, "task": "F3", "do": "work", "line": "writing farewell.py"},
  {"t": 13, "task": "F4", "do": "work", "line": "writing daypart.py"},
  {"t": 20, "task": "F3", "do": "work", "line": "writing test_farewell.py"},
  {"t": 26, "task": "F4", "do": "ask", "q": "Should daypart say \"Good night\" after 10 pm, instead of \"Good evening\"?", "answers": ["Yes", "No"]},
  {"t": 30, "task": "F3", "do": "work", "line": "running the tests: 4 passed"},
  {"t": 36, "task": "F3", "do": "merge", "line": "finished; merging, and running the test gate"},
  {"t": 44, "task": "F3", "do": "land", "line": "the tests passed: landed on main"},
  {"t": 2, "after": "answer", "task": "F4", "do": "work", "line": "writing daypart.py as you answered"},
  {"t": 9, "after": "answer", "task": "F4", "do": "work", "line": "running the tests: 6 passed"},
  {"t": 14, "after": "answer", "task": "F4", "do": "merge", "line": "finished; merging, and running the test gate"},
  {"t": 21, "after": "answer", "task": "F4", "do": "land", "line": "the tests passed: landed on main"}
 ]}
;
/* where the played-back run is at t seconds; ans: {at: when the person answered, pick} or null. Each task's state:
   'queued', 'working', 'asking', 'merging' or 'landed', with its last line. moments: the walkthrough steps that have
   happened on screen (start, session, needs, land); over: every task landed */
function playAt(rec,t,ans){
  const asked={};
  for(const e of rec.events)if(e.do==='ask')asked[e.task]=e.t;
  const when=e=>e.after==='answer'?(ans?ans.at+e.t:Infinity):e.t;
  const tasks=Object.keys(rec.tasks).map(id=>({id,title:rec.tasks[id],state:'queued',line:'waiting for a slot',since:0}));
  const moments=t>=0?['start']:[];
  const seen=e=>{if(!moments.includes(e))moments.push(e)};
  for(const e of rec.events.map(e=>({...e,at:when(e)})).filter(e=>e.at<=t).sort((a,b)=>a.at-b.at)){
    const k=tasks.find(x=>x.id===e.task);if(!k)continue;
    if(k.state==='queued')k.since=e.at;
    if(e.do==='ask'){k.state='asking';k.line='asked you a question';k.q=e.q;k.answers=e.answers;seen('needs');continue}
    k.state=e.do==='work'?'working':e.do==='merge'?'merging':e.do==='land'?'landed':k.state;k.line=e.line;delete k.q;
    seen(e.do==='land'?'land':'session');
  }
  if(ans)for(const k of tasks)if(asked[k.id]!=null&&k.state==='asking'){k.state='working';k.line='you answered '+ans.pick+': going on';delete k.q}
  const order=['start','session','needs','land'];
  return{t,tasks,moments:order.filter(m=>moments.includes(m)),needs:tasks.filter(k=>k.state==='asking'),over:tasks.every(k=>k.state==='landed')};
}
/* the sentence a walkthrough step adds while the example run plays: what to look at, or what it waits for */
function playSay(id,p){
  if(!['start','session','needs','land'].includes(id))return '';
  if(!p.moments.includes(id))return id==='needs'?'Wait a moment: an agent is about to ask you something below.':'Wait a moment: it happens below.';
  const w=p.tasks.filter(k=>k.state==='working'||k.state==='asking');
  return{start:'This is a recording of a run: no agent starts and no usage is spent.',
    session:w.length>1?'Two tasks are worked on side by side, each by its own agent: below is what each one does now.':'Below is what its agent does now.',
    needs:p.needs.length?'An agent asks you here; answer it below, and the rest of the run goes on meanwhile.':'You answered: that task goes on.',
    land:'A task finished, its tests passed, and it landed on main.'}[id];
}
/* the played-back run, drawn under the view: a row per task, its question with answers, and what landed. Each part
   says which step it shows (data-playat), for the card to point at */
function playHTML(p){
  const mm=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
  const word={queued:'queued',working:'working',asking:'needs you',merging:'merging',landed:'landed'};
  const rows=p.tasks.map(k=>`<div class="playrow"${k.state==='landed'?' data-playat="land"':k.state==='working'?' data-playat="session"':''} data-k="play:${k.id}" data-v="${k.state}"><span class="playdot ${k.state}"></span><b>${k.id}</b> <span class="grow">${E_(k.title)}</span><span class="small">${word[k.state]}${k.state==='queued'?'':' · '+mm(Math.max(0,p.t-k.since))}</span><div class="small playline">${E_(k.line)}</div></div>`).join('');
  const asks=p.needs.map(k=>`<div class="card need" data-playat="needs" data-k="playask:${k.id}"><div class="small">${k.id} asks you</div><div>${E_(k.q)}</div><div class="btns">${k.answers.map((a,i)=>`<button class="btn${i?'':' pri'}" data-playanswer="${E_(a)}">${E_(a)}</button>`).join('')}</div></div>`).join('');
  const end=p.over?`<div class="small" data-k="playend">That was a recording: no agent ran. Start run now starts a real run, on your own Claude usage.</div>`:'';
  return `<div class="card walkplay" data-k="play" data-playat="start"><div class="row"><div class="grow"><b>Example run</b> <span class="small">playback · no usage · ${mm(p.t)}</span></div><button class="btn" data-play="${p.over?'close':'stop'}">${p.over?'Close':'Stop'}</button></div>${rows}${asks}${end}</div>`;
}
/* F667: the mode a repo is for, asked once at its first setup (walk.py asks it in a terminal) and again when the
   Behaviour tab's mode changes: what each mode is for, and the settings it recommends, each with a one-line why. Plain
   JSON (walk.py reads it too). A key set by hand keeps its own value over these */
const WALK_MODES=
[
 {"mode": "rapid", "name": "Rapid", "for": "prototyping",
  "keys": [{"key": "run.review_min_lines", "value": 200, "why": "Small changes land without a review, so ideas move fast."},
           {"key": "run.merge_test", "value": false, "why": "Merges land without running the tests, so work reaches main at once."},
           {"key": "models.sizes", "value": {"simple": "sonnet"}, "why": "Simple tasks run on a cheaper, faster model."}]},
 {"mode": "normal", "name": "Normal", "for": "everyday work",
  "keys": []},
 {"mode": "careful", "name": "Careful", "for": "tests before each finish",
  "keys": []},
 {"mode": "production", "name": "Production", "for": "shipped code",
  "keys": [{"key": "run.approve", "value": true, "why": "You review changes by hand before any push."},
           {"key": "run.review_min_lines", "value": 0, "why": "Every change gets a review, however small."},
           {"key": "run.test_since", "value": "", "why": "Every merge runs the whole test gate, not just what changed."}]}
]
;
/* the recommended settings of mode m: [{key, value, why, own}], own when the key is set by hand (it stays). hand: the
   keys set by hand */
function modeOffer(m,hand){
  const x=WALK_MODES.find(o=>o.mode===m);if(!x)return [];
  return x.keys.map(k=>({...k,own:(hand||[]).includes(k.key)}));
}
