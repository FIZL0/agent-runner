/* F607: the drafts, kept in this browser over a reload */
const DRAFTS_KEY='ar-chatdrafts:'+CHATS_OF;
function draftsNow(){if(!S.drafts){try{S.drafts=JSON.parse(store.get(DRAFTS_KEY)||'[]')}catch(e){S.drafts=[]}if(!Array.isArray(S.drafts))S.drafts=[]}return S.drafts}
function draftsSet(l){S.drafts=l;store.set(DRAFTS_KEY,l.length?JSON.stringify(l):'')}
