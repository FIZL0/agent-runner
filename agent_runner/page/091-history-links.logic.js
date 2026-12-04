/* B995: a row's markup with its http(s) addresses as links that open in a new tab; an address over several spans is a link
   in each. The text is matched as escaped, so an address stops at an escaped < or >. full: the row fills its width, so an
   address at its end may go on in the next row. F652: prev is the row before's text when that row is full, next the row
   after's text: an address wrapped over two rows is one link in both; a markdown [label](address) is one link */
const PAST_URL=/https?:\/\/(?:(?!&lt;|&gt;|&quot;)[^\s<>"'`])+/g;
const PAST_MD=/\[([^\]\n]+)\]\((https?:\/\/[^\s()<>"'`]+)\)/g;
const pastHead=s=>{const m=/^(?:(?!&lt;|&gt;|&quot;)[^\s<>"'`])+/.exec(s);return m?m[0]:''};
const pastTrim=u=>{while(/[.,;:!?)\]}]$/.test(u)&&!/&\w+;$/.test(u))u=u.slice(0,-1);return u};
function pastLinked(h,full,prev,next){
  if(!h||h.indexOf('<a ')>=0)return h;
  const tail=prev?/https?:\/\/[^\s<>"'`]+$/.exec(prev):null;
  if(h.indexOf('://')<0&&!tail)return h;
  const parts=h.split(/(<[^>]*>)/), text=parts.filter((_,i)=>!(i%2)).join(''), found=[];
  if(tail){const sp=/^ {0,2}/.exec(text)[0].length, hd=pastHead(text.slice(sp));if(hd){const all=pastTrim(pastEsc(tail[0])+hd), n=all.length-pastEsc(tail[0]).length;if(n>0)found.push([sp,sp+n,all])}}
  for(const m of text.matchAll(PAST_MD))found.push([m.index,m.index+m[0].length,m[2]]);
  for(const m of text.matchAll(PAST_URL)){
    if(found.some(([s,e])=>m.index<e&&m.index+m[0].length>s))continue;
    let u=m[0];
    const nx=full&&!text.slice(m.index+u.length).trim()&&next?pastHead(pastEsc(next).replace(/^ {0,2}/,'')):'';
    if(nx){found.push([m.index,m.index+u.length,pastTrim(u+nx)]);continue}
    u=pastTrim(u);
    if(u.length>8)found.push([m.index,m.index+u.length,u]);
  }
  if(!found.length)return h;
  found.sort((x,y)=>x[0]-y[0]);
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
