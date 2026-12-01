/* F607: the chat drafts (S.drafts), kept in this browser over a reload */
const DRAFTS_KEY='ar-chatdrafts:'+CHATS_OF;
try{S.drafts=JSON.parse(store.get(DRAFTS_KEY)||'[]')}catch(e){S.drafts=[]}
if(!Array.isArray(S.drafts))S.drafts=[];
function chatDraftsSet(l){S.drafts=l;store.set(DRAFTS_KEY,l.length?JSON.stringify(l):'')}
