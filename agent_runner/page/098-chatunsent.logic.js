/* F748: the chats whose box keeps typed text not sent (texts: {name: kept text}); blank or only spaces is no draft */
function chatUnsentNames(rows,texts){
  texts=texts||{};
  return (rows||[]).map(x=>x&&x.name).filter(n=>n&&typeof texts[n]==='string'&&texts[n].trim()!=='');
}
/* F748: a chat row's markup with the small Draft line under its name (the Draft rows' second-line style) */
function chatUnsentMark(html){
  const at=html.indexOf('<span class="tt">');if(at<0)return html;
  const end=html.indexOf('</span>',at);if(end<0)return html;
  const cut=end+'</span>'.length;
  return html.slice(0,cut)+'<span class="dsub unsent">Draft</span>'+html.slice(cut);
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{chatUnsentNames,chatUnsentMark});
