/* B898: a new chat's first message is in a chat's transcript (entries), yet its outbox entry still says sending (the
   answer to new_control was lost, as when the run page's server restarted under it): that chat is the one it made.
   Gives {box: the outbox without the new chat and the messages waiting for it, ph: its stand-in '@cid'}, or ph ''
   when no new chat's words are there. Only a chat that started after the send (fresh) is passed in by the page. */
function obDelivered(box,entries,only){
  const l=box||[];
  for(const x of l){if(!x.newchat||x.state!=='sending'||(only&&'@'+x.cid!==only))continue;
    const ph='@'+x.cid, words=[x.ask||'',...l.filter(y=>y.name==='chat_to'&&String((y.args||{}).to||'')===ph).map(y=>String((y.args||{}).text||''))].filter(t=>t.trim());
    if(words.some(t=>!sentLeft([{text:t}],entries).length))return{box:l.filter(y=>y.cid!==x.cid&&String((y.args||{}).to||'')!==ph),ph};
  }
  return{box:l,ph:''};
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{obDelivered});
