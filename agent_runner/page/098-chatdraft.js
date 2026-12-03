/* F607: the chat drafts (S.drafts), kept in this browser over a reload */
const DRAFTS_KEY='ar-chatdrafts:'+CHATS_OF;
try{S.drafts=JSON.parse(store.get(DRAFTS_KEY)||'[]')}catch(e){S.drafts=[]}
if(!Array.isArray(S.drafts))S.drafts=[];
function chatDraftsSet(l){S.drafts=l;store.set(DRAFTS_KEY,l.length?JSON.stringify(l):'')}
/* F617: drop the drafts the reader left; a reload leaves them all (the page opens on no draft) */
const chatDraftText=k=>store.get(DRAFT_KEY(k))||'';
function chatDraftsLeave(){const l=chatDraftKeep(S.drafts,S.thread,chatDraftText);if(JSON.stringify(l)!==JSON.stringify(S.drafts||[]))chatDraftsSet(l)}
/* F632: a draft whose words are only in the draft (the box's store lost them) puts them back in its box */
for(const d of S.drafts)if(d&&d.text&&!chatDraftText(chatDraftKey(d)))store.set(DRAFT_KEY(chatDraftKey(d)),d.text);
chatDraftsSet(chatDraftKeep(S.drafts,'',chatDraftText));
