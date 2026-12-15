/* The lab's own tools: the lab has no run and no devices file, so the page gives the Tools page made-up ones, a card in
   each of its states, and answers its presses as a run's /tools would. Nothing real is reached, started or kept */
const LAB_TOML='runner.toml';
const LAB_TOOLS={
 devices:[
  {name:'macmini',kind:'ssh',description:'Builds and signs the Mac app. Leave its keychain unlocked.',exclusive:true,host:'macmini.example',user:'builder',port:22,used:true,ago:240,
   hostkey:{fp:'SHA256:lab0example0fingerprint0macmini',type:'ED25519',changed:'2025-01-01'},
   secrets:{key:{changed:'2025-01-01',fp:'SHA256:lab0example0key',pub:'ssh-ed25519 LAB-EXAMPLE-PUBLIC-KEY'}},
   buttons:[{label:'Disk space',cmd:'ssh macmini.example df -h'},{label:'Restart',cmd:'ssh macmini.example sudo reboot',confirm:'Restart the Mac? A build on it stops.'}]},
  {name:'testrig',kind:'other',description:'A phone on a stand, with a page that shows its screen.',exclusive:true,reach:'vnc://testrig.example:5900',page:'http://testrig.example:8080',start:'npm start',folder:'~/repos/testrig',used:true,ago:60,page_state:'stopped'},
  {name:'oldpi',kind:'ssh',description:'',exclusive:false,host:'oldpi.example',user:'pi',port:22,used:false}],
 toml:[
  {name:'emulator',label:'Android emulator',description:'Runs the app for the phone tests.',used:true,state:'busy',words:'in use by s1',ago:120,page:'http://emulator.example:6080',start:'emulator-web',page_state:'running',buttons:[{label:'Wipe data',cmd:'emulator -wipe-data',confirm:'Wipe the emulator?'}]},
  {name:'staging',label:'Staging site',description:'The site before it goes out.',used:true,state:'missing',words:'nothing answers on its port',ago:300,page:'http://staging.example:3000',start:'make staging',page_state:'failed',lines:['Starting staging…','Error: port 3000 is taken']}],
 logins:[{name:'app-store',purpose:'Uploads a build to the store.',user:'builds@example.com',twofa:'the office phone',projects:['demo'],set:true,changed:'2025-01-01'}]};
const LAB_LINKS={ok:true,links:[{label:'From anywhere (Tailscale, https)',url:'https://lab.example/?t=example'},{label:'On the local network',url:'http://lab.example:8787/?t=example'}],
 launches:[{label:'Released version (installed)',cmd:'agent-runner'},{label:'Main checkout (newest landed work)',cmd:'~/repos/agent-runner/run'}]};
/* what this browser kept of them, else the examples */
function labToolsParse(text){
  let j=null;try{j=JSON.parse(text||'null')}catch(e){}
  return j&&['devices','toml','logins'].every(k=>Array.isArray(j[k]))?j:JSON.parse(JSON.stringify(LAB_TOOLS));
}
/* the tools answer, as the run's GET /tools gives it. now: seconds */
function labTools(kept,now,terminals=0){
  const run=t=>t.page&&t.start?{state:t.page_state||'stopped',lines:t.page_state==='failed'?t.lines||[]:[]}:null, at=t=>t.at||(t.ago?now-t.ago:0);
  const dev=kept.devices.map(t=>({hostkey:null,secrets:{},...t,label:t.name,source:'device',run:run(t),state:t.used&&at(t)?'free':'',words:t.used?at(t)?'free':'':'not used by this project',at:t.used?at(t):0}));
  const ssh=dev.filter(t=>t.kind==='ssh').map(t=>({name:t.name,ssh:t.alias||`${t.user?t.user+'@':''}${t.host}${Number(t.port||22)===22?'':` -p ${t.port}`}`,here:false}));
  return{ok:true,lab:true,tools:[...kept.toml.map(t=>({...t,source:LAB_TOML,exclusive:true,run:run(t),at:at(t)})),...dev],machines:[{name:'lab',ssh:'',here:true},...ssh],
    aliases:['buildbox'],secure:true,https:'',logins:kept.logins,terminals};
}
/* one press on the Tools page: {kept, answer}. What is typed as a secret is never in either: only that it is set */
function labToolDone(was,a,now){
  const kept=JSON.parse(JSON.stringify(was)), today=new Date(now*1000).toISOString().slice(0,10), text=k=>String(a[k]||'').trim();
  const yes=(out,more)=>({kept,answer:{ok:true,out,...more}}), no=(out,more)=>({kept:was,answer:{ok:false,out,...more}});
  const devs=kept.devices, dev=devs.find(t=>t.name===a.name), toml=kept.toml.find(t=>t.name===a.name);
  const badName=(n,list)=>!/^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$/.test(n)?'the name is letters, digits, - and _, not a dash first, 40 at most':list.some(x=>x.name.toLowerCase()===n.toLowerCase())?'that name is taken':'';
  if(a.op==='save'||a.op==='custom'){
    const old=a.edit?devs.find(t=>t.name===a.edit):null, name=text('name')||a.edit||'', ssh=a.op==='save'&&a.kind!=='other';
    if(a.edit&&!old)return no('there is no such device');
    const bad=badName(name,[...devs.filter(t=>t!==old),...kept.toml]);if(bad)return no(bad);
    if(ssh&&!text('alias')&&!text('host'))return no('the host is a name or an address');
    if(!ssh&&!text('reach'))return no('say the command or address agents use to reach it');
    if(text('start')&&!text('page')&&!ssh)return no('a start command needs the web page it starts');
    if(text('page')&&!ssh&&!/^https?:\/\/\S+$/i.test(text('page')))return no('the web page is an address that starts with http:// or https://');
    const btns=(a.buttons||[]).map(b=>Object.fromEntries(Object.entries(b).filter(([,v])=>String(v).trim()))), short=btns.findIndex(b=>!b.label||!b.cmd);
    if(short>=0)return no(`button ${short+1} needs a ${btns[short].label?'cmd':'label'}`);
    const t={name,kind:ssh?'ssh':'other',description:text('description'),exclusive:a.exclusive===true,buttons:btns,used:old?old.used:true};
    if(!ssh){t.reach=text('reach');if(text('page'))Object.assign(t,{page:text('page'),start:text('start'),folder:text('folder')})}
    else if(text('alias'))t.alias=text('alias');
    else Object.assign(t,{host:text('host'),user:text('user'),port:Number(text('port'))||22});
    const same=old&&['kind','alias','host','user','port'].every(k=>String(old[k]||'')===String(t[k]||''));
    if(old){for(const k of ['at','ago'])if(old[k])t[k]=old[k];if(old.secrets&&ssh&&!t.alias)t.secrets=old.secrets;if(same&&old.hostkey)t.hostkey=old.hostkey;if(old.start===t.start&&old.page_state)Object.assign(t,{page_state:old.page_state,lines:old.lines})}
    if(old)devs[devs.indexOf(old)]=t;else devs.push(t);
    return yes(old?`${name} is saved`:`${name} is added, and this project uses it${text('describe')?'. The lab queues no task for its description':''}`);
  }
  if(a.op==='login_save'){
    const old=kept.logins.find(l=>l.name===a.name), bad=old?'':badName(text('name'),[]);
    if(bad)return no(bad);
    if(!a.password&&!(old&&old.set))return no('the password is empty');
    const l={name:text('name'),purpose:text('purpose'),user:text('user'),twofa:text('twofa'),projects:text('projects').split(',').map(p=>p.trim()).filter(Boolean),set:true,changed:a.password?today:old.changed};
    if(old)kept.logins[kept.logins.indexOf(old)]=l;else kept.logins.push(l);
    return yes(`login ${l.name} is saved`);
  }
  if(a.op==='login_remove'){kept.logins=kept.logins.filter(l=>l.name!==a.name);return yes(`login ${a.name} is removed, its password too`)}
  const t=a.source===LAB_TOML?toml:dev;
  if(!t)return no('there is no such device');
  if(a.op==='remove'){kept.devices=devs.filter(x=>x!==t);return yes(`${t.name} is removed, its secrets too`)}
  if(a.op==='use'){t.used=a.on===true;return yes(`This project ${t.used?'uses':'does not use'} ${t.name}`)}
  if(a.op==='test'){
    if(t.kind==='ssh'&&!t.hostkey)return no(`${t.name} answers. Compare its fingerprint with the device, then accept it.`,{hostkey:{fp:`SHA256:lab0example0${t.name}`,type:'ED25519',was:''}});
    t.at=now;return yes(t.kind==='ssh'?`Connected to ${t.name}`:`${t.name} can be reached`);
  }
  if(a.op==='accept'){t.hostkey={fp:a.fp,type:'ED25519',changed:today};t.at=now;return yes(`Fingerprint accepted. Connected to ${t.name}`)}
  if(a.op==='start'||a.op==='stop'){t.page_state=a.op==='start'?'running':'stopped';return yes(`${t.name} is ${t.page_state}`,{state:t.page_state,lines:[]})}
  if(a.op==='press'){
    const b=(t.buttons||[]).find(x=>x.label===a.button);if(!b)return no(`${t.name} has no such button`);
    if(b.confirm&&a.confirm!==b.confirm)return no(b.confirm,{ask:b.confirm});
    return yes(`${b.label}: done`,{exit:0,lines:[`$ ${b.cmd}`,'(The lab ran nothing: this is an example.)']});
  }
  const word={key:'private key',passphrase:'key passphrase',password:'password'}[a.what], s=t.secrets=t.secrets||{};
  if(a.op==='secret'&&word){
    if(!text(a.what))return no(`the ${word} is empty`);
    s[a.what]={changed:today,...(a.what==='key'?{fp:'SHA256:lab0example0key',pub:'ssh-ed25519 LAB-EXAMPLE-PUBLIC-KEY'}:{})};
    if(a.what==='key'){delete s.passphrase;if(text('passphrase'))s.passphrase={changed:today}}
    return yes(`The ${word} of ${t.name} is set`);
  }
  if(a.op==='unsecret'&&word){delete s[a.what];if(a.what==='key')delete s.passphrase;return yes(`The ${word} of ${t.name} is removed`)}
  if(a.op==='keypair'){delete s.passphrase;s.key={changed:today,fp:'SHA256:lab0example0key',pub:'ssh-ed25519 LAB-EXAMPLE-PUBLIC-KEY'};return yes('A key pair is made. Add its public key to ~/.ssh/authorized_keys on the device.')}
  return no(`The lab cannot do that (${a.op}).`);
}
/* the example terminal: it shows what is typed and runs nothing. terms: {id: {buf, line}}, changed in place */
function labTerm(terms,a){
  const hi='lab $ ', t=terms[a.id];
  if(a.op==='term_open'){const id=`lab${Math.max(0,...Object.keys(terms).map(k=>+k.slice(3)))+1}`;terms[id]={buf:`An example terminal: the lab runs nothing.\r\n${hi}`,line:''};return{ok:true,id,out:''}}
  if(a.op==='term_places')return{ok:true,out:'',places:[{where:'project',label:'Project'},{where:'home',label:'Home'},{where:'task:F1',label:'F1'}]};
  if(a.op==='term_close_all'){const n=Object.keys(terms).length;for(const k of Object.keys(terms))delete terms[k];return{ok:true,out:`${n} terminal${n===1?'':'s'} ended`}}
  if(!t)return{ok:false,out:'the terminal has ended'};
  if(a.op==='term_close'){delete terms[a.id];return{ok:true,out:'the terminal has ended'}}
  if(a.op==='term_read')return{ok:true,out:'',data:t.buf.slice(a.at||0),at:t.buf.length,ended:false};
  for(const ch of String(a.data||'').replace(/\x1b\[[A-Z]/g,'')){
    if(ch==='\n'||ch==='\r'){t.buf+=`\r\n${t.line.trim()?'(The lab runs nothing.)\r\n':''}${hi}`;t.line=''}
    else if(ch==='\x03'){t.buf+=`^C\r\n${hi}`;t.line=''}
    else if(ch>=' '&&ch!=='\x7f'){t.buf+=ch;t.line+=ch}
  }
  return{ok:true,out:''};
}
