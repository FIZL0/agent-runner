// T58: real mouse hover on chat list rows via Chromium DevTools protocol (headless), frames during the slide-in.
// Run from the worktree: node journal/2026-12-08-T58-hover-check/hover.mjs
import {readFileSync,readdirSync,writeFileSync} from 'node:fs';
import {spawn} from 'node:child_process';
const dir='agent_runner/page/', out='journal/2026-12-08-T58-hover-check/';
const css=readdirSync(dir).filter(f=>f.endsWith('.css')).sort().map(f=>readFileSync(dir+f,'utf8')).join('\n').replaceAll('(hover:hover)','all').replaceAll('(hover:none)','not all');  // headless chromium reports hover:none and ignores the CDP media override: force the pointer rules
const ic=p=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">${p}</svg>`;
const T=ic('<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>'),P=ic('<path d="M12 17v5M5 17h14l-2-6V4H7v7z"/>'),E=ic('<path d="M4 20h4L19 9l-4-4L4 16z"/>');
const row=(n,t,pin)=>`<div class="crow${pin?' pinned':''}" data-crow="${n}"><button class="thread"><span class="t"><span class="tt">${t}</span></span></button><button class="ren">${E}</button><button class="pin${pin?' on':''}">${P}</button><button class="del">${T}</button></div>`;
const html=`<!doctype html><html><head><meta charset="utf-8"><style>${css}</style><style>.sidein{width:280px}</style></head><body><div class="sidein">
${row('a','Fix the release workflow on the build',0)}${row('b','Short one',0)}${row('c','A pinned chat with a long title here',1)}</div></body></html>`;
writeFileSync('/tmp/t58-fixture.html',html);
const port=9333+Math.floor(Math.random()*500);
const ch=spawn('chromium',['--headless=new','--no-sandbox','--disable-gpu',`--remote-debugging-port=${port}`,'--user-data-dir=/tmp/t58-prof','--window-size=400,320','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let tgt;for(let i=0;i<50&&!tgt;i++){await sleep(200);try{tgt=(await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t=>t.type==='page')}catch{}}
const ws=new WebSocket(tgt.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
let id=0;const pend={};ws.onmessage=e=>{const m=JSON.parse(e.data);if(pend[m.id]){pend[m.id](m.result);delete pend[m.id]}};
const cmd=(method,params={})=>new Promise(r=>{pend[++id]=r;ws.send(JSON.stringify({id,method,params}))});
const shot=async n=>{const r=await cmd('Page.captureScreenshot',{clip:{x:0,y:0,width:300,height:160,scale:2}});writeFileSync(out+n+'.png',Buffer.from(r.data,'base64'))};
await cmd('Emulation.setEmulatedMedia',{features:[{name:'hover',value:'hover'},{name:'pointer',value:'fine'}]});
await cmd('Page.enable');await cmd('Page.navigate',{url:'file:///tmp/t58-fixture.html'});await sleep(800);
const ev=async js=>(await cmd('Runtime.evaluate',{expression:js,returnByValue:true})).result.value;
const st=`JSON.stringify([...document.querySelectorAll('.crow')].map(r=>({tt:r.querySelector('.tt').offsetWidth<r.querySelector('.tt').scrollWidth?'cut':'whole',hover:r.matches(':hover'),pin:getComputedStyle(r.querySelector('.pin')).opacity,del:getComputedStyle(r.querySelector('.del')).transform})))`;
const log=[];
log.push('media hover:hover='+await ev(`matchMedia('(hover:hover)').matches`));log.push('idle '+await ev(st));await shot('0-idle');
const b=JSON.parse(await ev(`JSON.stringify(document.querySelector('.crow').getBoundingClientRect())`));
await cmd('Input.dispatchMouseEvent',{type:'mouseMoved',x:b.x+40,y:b.y+b.height/2});
await sleep(40);log.push('40ms '+await ev(st));await shot('1-40ms');
await sleep(300);log.push('340ms '+await ev(st));await shot('2-settled');
await cmd('Input.dispatchMouseEvent',{type:'mouseMoved',x:390,y:310});await sleep(400);log.push('left '+await ev(st));await shot('3-left');
writeFileSync(out+'log.txt',log.join('\n')+'\n');console.log(log.join('\n'));ws.close();ch.kill();
