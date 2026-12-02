/* F607: a chat draft is a new chat with no message yet ({id, at, model}): the + Chat makes another each time, the Chats
   list shows each as a Draft row with its model, and the first message makes it a normal chat (chatDraftDrop). */
function chatDraftAdd(drafts,now,model){const l=drafts||[];let n=now||0;while(l.some(d=>d.id==='d'+n))n++;
  const d={id:'d'+n,at:now,model:model||''};return{drafts:l.concat([d]),draft:d}}
const chatDraftCtx=d=>({kind:'chat',id:d.id,label:'New chat'});
const chatDraftKey=d=>'+chat:'+d.id;
function chatDraftDrop(drafts,key){return (drafts||[]).filter(d=>chatDraftKey(d)!==key)}
/* the Draft rows, newest first: {name, label, sub} */
function chatDraftRows(drafts){return (drafts||[]).slice().sort((a,b)=>(b.at||0)-(a.at||0)).map(d=>({name:chatDraftKey(d),label:'New chat',sub:'Draft'+(d.model?' · '+d.model:'')}))}
/* F617: a draft has no message, so once the reader leaves it (another chat, view, page or a reload) it goes: only the open one stays */
function chatDraftKeep(drafts,thread){return (drafts||[]).filter(d=>chatDraftKey(d)===thread)}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{chatDraftAdd,chatDraftCtx,chatDraftKey,chatDraftDrop,chatDraftRows,chatDraftKeep});
