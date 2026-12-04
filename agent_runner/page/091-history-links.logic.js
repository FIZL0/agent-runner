/* B995: a row's markup with its http(s) addresses as links that open in a new tab; an address over several spans is a link
   in each. The text is matched as escaped, so an address stops at an escaped < or >. full: the row fills its width, so an
   address at its end may go on in the next row: it is left plain rather than linked to a part of it */
const PAST_URL=/https?:\/\/(?:(?!&lt;|&gt;|&quot;)[^\s<>"'`])+/g;
function pastLinked(h,full){
  if(!h||h.indexOf('://')<0||h.indexOf('<a ')>=0)return h;
  const parts=h.split(/(<[^>]*>)/), text=parts.filter((_,i)=>!(i%2)).join(''), found=[];
  for(const m of text.matchAll(PAST_URL)){
    if(full&&!text.slice(m.index+m[0].length).trim())continue;
    let u=m[0];while(/[.,;:!?)\]}]$/.test(u)&&!/&\w+;$/.test(u))u=u.slice(0,-1);
    if(u.length>8)found.push([m.index,m.index+u.length,u]);
  }
  if(!found.length)return h;
  let at=0;
  return parts.map((p,i)=>{
    if(i%2)return p;
    const a=at;at+=p.length;let out='',k=0;
    for(const [s,e,u] of found){
      const x=Math.max(s,a)-a, y=Math.min(e,at)-a;if(x>=y)continue;
      out+=p.slice(k,x)+`<a class="hl" href="${u.replace(/"/g,'%22')}" target="_blank" rel="noopener">${p.slice(x,y)}</a>`;k=y;
    }
    return out+p.slice(k);
  }).join('');
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{pastLinked});
