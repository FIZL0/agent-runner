/* F118: the chats picked for delete after a click on `name`: `names` the chats in list order, `sel` those picked,
   `last` the last one clicked, `how` 'toggle' (Ctrl/Cmd+click: in or out), 'range' (Shift+click: every chat from
   `last` to `name`), else a plain click (nothing picked, `name` the new last). */
function chatPick(names,sel,last,name,how){
  names=names||[];const ok=n=>names.includes(n);
  const order=s=>names.filter(n=>s.has(n));
  let s=new Set((sel||[]).filter(ok));
  if(how==='range'&&names.includes(name)&&names.includes(last)){
    const [a,b]=[names.indexOf(last),names.indexOf(name)].sort((x,y)=>x-y);
    return{sel:order(new Set(names.slice(a,b+1).filter(ok))),last};
  }
  if(how==='toggle'||how==='range'){if(ok(name)){s.has(name)?s.delete(name):s.add(name)}return{sel:order(s),last:name}}
  return{sel:[],last:name};
}
/* F133: the Chats list once `name` is dropped at place `to` (counted without it); pinned chats (`pins`) stay first */
