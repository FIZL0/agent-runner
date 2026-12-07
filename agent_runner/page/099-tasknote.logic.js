/* F552 (K30 A): a task's or landing's text as a note: the plan line's "- [ ] **ID** (kind, pri)" goes (the card's head has it),
   its "(…)" words and "| key: value" tail become tags, its files a list; the rest is markdown, a heading a block of its own */
function taskTextParts(text){
  const ls=String(text||'').replace(/\r/g,'').split('\n');const tags=[];let files=[];
  const m=/^\s*- \[.\] \*\*[^*]+\*\*\s*(.*)$/.exec(ls[0]||'');
  if(m){let line=m[1];let blk=null;
    /* B1028: a blocked ([~]) line's "BLOCKED: …" tail is a tag, not body */
    const bm=/\s*(?:\|\s*)?BLOCKED:\s*(.*)$/.exec(line);if(bm){blk=bm[1].trim();line=line.slice(0,bm.index)}const p=/^\(([^)]*)\)\s*/.exec(line);
    if(p){p[1].split(',').map(s=>s.trim()).filter(Boolean).forEach(s=>tags.push(s));line=line.slice(p[0].length)}
    const segs=line.split(/\s+\|\s+(?=[a-z][a-z -]{0,20}: )/);line=segs.shift();
    for(const s of segs){const kv=/^([\w -]+):\s*(.*)$/.exec(s);if(!kv)continue;
      if(kv[1].trim()==='files')files=kv[2].split(',').map(f=>f.trim()).filter(Boolean);else tags.push(`${kv[1].trim()}: ${kv[2].trim()}`)}
    if(blk!==null)tags.push(`blocked: ${blk}`);
    ls[0]=line}
  const body=ls.map(l=>/^#{1,4} /.test(l)?`\n${l}\n`:l).join('\n').trim();
  return{body,tags,files}}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{taskTextParts});
