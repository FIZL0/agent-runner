/* F607: the chat drafts (S.drafts), kept in this browser over a reload */
const DRAFTS_KEY='ar-chatdrafts:'+CHATS_OF;
try{S.drafts=JSON.parse(store.get(DRAFTS_KEY)||'[]')}catch(e){S.drafts=[]}
if(!Array.isArray(S.drafts))S.drafts=[];
function chatDraftsSet(l){S.drafts=l;store.set(DRAFTS_KEY,l.length?JSON.stringify(l):'')}
/* F617: drop the drafts the reader left; a reload leaves them all (the page opens on no draft) */
function chatDraftsLeave(){const l=chatDraftKeep(S.drafts,S.thread);if(l.length!==(S.drafts||[]).length)chatDraftsSet(l)}
chatDraftsSet(chatDraftKeep(S.drafts,''));
