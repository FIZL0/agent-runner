const fs=require('fs'),P='/home/rycs/repos/agent-runner/.worktrees/x/'.replace(/.*/,process.argv[2]);
const files=fs.readdirSync(P).sort();const css=files.filter(f=>f.endsWith('.css')).map(f=>fs.readFileSync(P+f,'utf8')).join('\n');
const src=files.filter(f=>f.endsWith('.js')).map(f=>fs.readFileSync(P+f,'utf8')).join('\n');
const fn=name=>{const i=src.indexOf('function '+name+'(');let d=0,j=src.indexOf('{',i);for(let k=j;k<src.length;k++){if(src[k]==='{')d++;else if(src[k]==='}'&&!--d)return src.slice(i,k+1)}};
const line=name=>src.match(new RegExp('^const '+name+'=[\\s\\S]*?^(?=const |let |function )','m'))[0];
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;'),S={thread:'',rowKeys:{}},chatKey=n=>n;
eval(line('ic').replace(/^const /,'var ')+';'+line('I').replace(/^const /,'var ')+';'+line('standRow').replace(/^const /,'var ')+';'+fn('standDel'));
const rows=[{name:'@k1',say:'Fix the login page',state:'sending',stand:true},{name:'@k2',say:'Draft the release notes',state:'failed',stand:true}].map(x=>standDel(standRow(x),x)).join('');
fs.writeFileSync('row.html',`<!doctype html><meta name=viewport content="width=device-width"><style>${css}</style><style>.crow .del{opacity:1}</style><body><div class="side" style="width:300px;padding:8px">${rows}</div>`);
