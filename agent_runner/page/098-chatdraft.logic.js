/* F607: a draft is a new chat with no message yet ({id, at, model}): the + Chat makes another each time, the Chats list
   shows each as a Draft row with its model, and the first message makes it a normal chat (draftDrop). */
function draftAdd(drafts,now,model){const l=drafts||[];let n=l.length+1;while(l.some(d=>d.id==='d'+n))n++;
  const d={id:'d'+n,at:now,model:model||''};return{drafts:l.concat([d]),draft:d}}
const draftCtx=d=>({kind:'chat',id:d.id,label:'New chat'});
const draftKey=d=>'+chat:'+d.id;
function draftDrop(drafts,key){return (drafts||[]).filter(d=>draftKey(d)!==key)}
/* the Draft rows, newest first: {name, label, sub} */
function draftRows(drafts){return (drafts||[]).slice().sort((a,b)=>(b.at||0)-(a.at||0)).map(d=>({name:draftKey(d),label:'New chat',sub:'Draft'+(d.model?' · '+d.model:'')}))}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{draftAdd,draftCtx,draftKey,draftDrop,draftRows});
