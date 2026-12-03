/* F607: a chat draft is a new chat with no message yet ({id, at, model}): the + Chat makes another each time, the Chats
   list shows each as a Draft row with its model, and the first message makes it a normal chat (chatDraftDrop). */
function chatDraftAdd(drafts,now,model){const l=drafts||[];let n=now||0;while(l.some(d=>d.id==='d'+n))n++;
  const d={id:'d'+n,at:now,model:model||''};return{drafts:l.concat([d]),draft:d}}
const chatDraftCtx=d=>({kind:'chat',id:d.id,label:'New chat'});
const chatDraftKey=d=>'+chat:'+d.id;
function chatDraftDrop(drafts,key){return (drafts||[]).filter(d=>chatDraftKey(d)!==key)}
/* the Draft rows, newest first: {name, label, sub} */
function chatDraftRows(drafts){return (drafts||[]).slice().sort((a,b)=>(b.at||0)-(a.at||0)).map(d=>({name:chatDraftKey(d),label:'New chat',sub:'Draft'+(d.model?' · '+d.model:'')}))}
/* F617: a Draft row with the trash Delete of the other chat rows (on touch, behind its three dots); Delete only drops the draft */
function draftRow(x){const n=x.name,on=S.rowOpen===n,del=`<button data-draftdel="${esc(n)}" aria-label="Delete this draft" title="Delete this draft">${I.trash}</button>`;
  return `<div class="crow draft${on?' open':''}" data-k="draft:${esc(n)}"><button class="thread ${S.thread===n?'on':''}" data-draft="${esc(n)}"><span class="t"><span class="tt">${esc(x.label)}</span><span class="dsub">${esc(x.sub)}</span></span></button>${del.replace('<button ','<button class="del" ')}${on?`<span class="rowacts" role="group" aria-label="This draft">${del}</span>`:`<button class="rowmenu" data-rowmenu="${esc(n)}" aria-expanded="false" aria-label="More for this draft">${I.dots}</button>`}</div>`}
/* F617: a draft has no message, so once the reader leaves it (another chat, view, page or a reload) it goes: only the open one stays */
/* F632: unless its box holds text (textOf(key), the box's stored words): that draft stays, its text kept with it */
function chatDraftKeep(drafts,thread,textOf){return (drafts||[]).map(d=>{const t=textOf?String(textOf(chatDraftKey(d))||''):'';return t.trim()?Object.assign({},d,{text:t}):d})
  .filter(d=>chatDraftKey(d)===thread||String(d.text||'').trim()&&(!textOf||String(textOf(chatDraftKey(d))||'').trim()))}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{chatDraftAdd,chatDraftCtx,chatDraftKey,chatDraftDrop,chatDraftRows,chatDraftKeep});
