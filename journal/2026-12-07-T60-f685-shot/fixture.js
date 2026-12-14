// T60: the session chip row of a live chat with session tasks, drawn by the page's own logic and CSS, for `run shot`.
// node journal/2026-12-07-T60-f685-shot/fixture.js > build/t60.html
const fs=require('fs'),path=require('path');
const dir=path.join(__dirname,'..','..','agent_runner','page');
const files=fs.readdirSync(dir).sort();
const L={};
{const m={exports:{}};new Function('module',files.filter(f=>f.endsWith('.logic.js')).map(f=>fs.readFileSync(path.join(dir,f),'utf8')).join('\n'))(m);Object.assign(L,m.exports)}
const css=files.filter(f=>f.endsWith('.css')).map(f=>fs.readFileSync(path.join(dir,f),'utf8')).join('\n');
const icon={work:'<span class="livedot"></span>',update:'<span class="bdot"></span>'};
const row=(chips,tchip)=>`<div class="schips" role="group" aria-label="The session">${chips.map(c=>`<button type="button" class="chip${c.key==='update'?' up':''}">${icon[c.key]||''}${c.key==='work'?'<span data-workfor>Working</span>':c.label}</button>`).join('')}${tchip}</div>`;
const live={mode:'default',tasks:[{kind:'shell',running:true},{kind:'shell',running:true},{kind:'agent',running:true}]};
const busy=L.sessionChips({foot:{update:true},live,working:true});
const model=L.sessionChips({live:{},working:true,model:'Anthropic claude-sonnet-4'});
const tchip=L.chatTaskChip('c3',2);
const box='<div class="box"><textarea rows="1" style="width:100%">Message</textarea></div>';
console.log(`<!doctype html><html><head><meta name="viewport" content="width=device-width"><style>${css}</style></head><body>
<h3>busy agent session + Tasks chip</h3><div class="dock">${row(busy,tchip)}${box}</div>
<h3>harness chat (model) + Tasks chip</h3><div class="dock">${row(model,tchip)}${box}</div>
<h3>whole feed, no model: Tasks chip alone</h3><div class="dock"><div class="schips" role="group">${tchip}</div>${box}</div>
</body></html>`);
