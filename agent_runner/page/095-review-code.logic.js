/* A change's code on the Review tab: its diff (git's own text) as files with numbered lines, and how those are drawn.
   A file: {path, was (its old name), add, del, mark ('new', 'deleted', 'renamed' or ''), rows}; a row: {k: 'h' a hunk's
   heading, 'a' added, 'd' removed, 'c' unchanged, 'n' a note; o, n: its old and new line numbers; s: its words} */
function revFiles(text){
  const out=[];let f=null,o=0,n=0,left=0,right=0;
  for(const l of String(text||'').split('\n')){
    if(left>0||right>0){  // inside a hunk: its heading says how many lines, so a removed '-- x' is never read as a heading
      if(l[0]==='+'){f.rows.push({k:'a',o:'',n:n++,s:l.slice(1)});f.add++;right--;continue}
      if(l[0]==='-'){f.rows.push({k:'d',o:o++,n:'',s:l.slice(1)});f.del++;left--;continue}
      if(l[0]!=='\\'){if(l[0]===' '||l===''){f.rows.push({k:'c',o:o++,n:n++,s:l.slice(1)});left--;right--;continue}left=right=0}
    }
    let m;
    if(m=/^diff --git a\/(.*) b\/(.*)$/.exec(l)){f={path:m[2],was:m[1]===m[2]?'':m[1],add:0,del:0,mark:m[1]===m[2]?'':'renamed',rows:[]};out.push(f)}
    else if(!f)continue;
    else if(m=/^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@ ?(.*)$/.exec(l)){o=+m[1];n=+m[3];left=m[2]==null?1:+m[2];right=m[4]==null?1:+m[4];f.rows.push({k:'h',o:'',n:'',s:m[5]||`Line ${m[3]}`})}
    else if(/^new file/.test(l))f.mark='new';
    else if(/^deleted file/.test(l))f.mark='deleted';
    else if(/^Binary files /.test(l))f.rows.push({k:'n',o:'',n:'',s:'Not text, so its lines are not shown.'});
  }
  return out;
}
const revSum=fs=>fs.reduce((t,f)=>({add:t.add+f.add,del:t.del+f.del}),{add:0,del:0});
const revNums=x=>`<span class="revnum"><span class="add">+${x.add}</span> <span class="del">−${x.del}</span></span>`;
const revCount=fs=>`${fs.length} file${fs.length===1?'':'s'}`;
/* the list of files: a press goes to one; attr(i) is that press */
const revListHTML=(fs,attr)=>fs.map((f,i)=>{const at=f.path.lastIndexOf('/')+1;
  return `<button class="revfile" ${attr(i)} title="${E_(f.path)}"><span class="grow"><span class="ell">${E_(f.path.slice(at))}</span>${at?`<span class="small ell">${E_(f.path.slice(0,at-1))}</span>`:''}</span>${f.mark?`<span class="small">${f.mark}</span>`:''}${revNums(f)}</button>`}).join('');
const REV_SIGN={a:'+',d:'−'};
const revRowHTML=r=>r.k==='h'||r.k==='n'?`<div class="revl ${r.k}"><code>${E_(r.s)}</code></div>`
  :`<div class="revl ${r.k}"><i class="old">${r.o}</i><i>${r.n}</i><b>${REV_SIGN[r.k]||''}</b><code>${E_(r.s)||' '}</code></div>`;
const revDiffHTML=fs=>fs.map((f,i)=>`<section class="revsec" data-revsec="${i}" aria-label="${E_(f.path)}"><div class="revpath"><span class="grow">${f.was?`${E_(f.was)} → `:''}${E_(f.path)}</span>${f.mark?`<span class="small">${f.mark}</span>`:''}${revNums(f)}</div><div class="revcode"><div>${f.rows.map(revRowHTML).join('')||'<div class="revl n"><code>No lines changed.</code></div>'}</div></div></section>`).join('');
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{revFiles,revSum,revListHTML,revDiffHTML});
