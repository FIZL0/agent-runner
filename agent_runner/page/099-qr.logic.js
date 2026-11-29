/* --- F543: a QR code of a text (byte mode, error correction M), drawn as an SVG: the device invite's link, to open on a
   phone by its camera. After Project Nayuki's QR Code generator (MIT), cut down to what the page needs ------------- */
const QR_ECC=[-1,10,16,26,18,24,16,18,22,22,26,30,22,22,24,24,28,28,26,26,26,26,28,28,28,28,28,28,28,28,28,28,28,28,28,28,28,28,28,28,28];
const QR_BLOCKS=[-1,1,1,1,2,2,4,4,4,5,5,5,8,9,9,10,10,11,13,14,16,17,17,18,20,21,23,25,26,28,29,31,33,35,37,38,40,43,45,47,49];
function qrRawModules(v){let r=(16*v+128)*v+64;if(v>=2){const n=Math.floor(v/7)+2;r-=(25*n-10)*n-55;if(v>=7)r-=36}return r}
const qrDataCodewords=v=>Math.floor(qrRawModules(v)/8)-QR_ECC[v]*QR_BLOCKS[v];
function qrMul(x,y){let z=0;for(let i=7;i>=0;i--){z=(z<<1)^((z>>>7)*0x11D);z^=((y>>>i)&1)*x}return z}
function qrDivisor(d){const r=new Array(d).fill(0);r[d-1]=1;let root=1;
  for(let i=0;i<d;i++){for(let j=0;j<d;j++){r[j]=qrMul(r[j],root);if(j+1<d)r[j]^=r[j+1]}root=qrMul(root,2)}return r}
function qrRemainder(data,div){const r=div.map(()=>0);
  for(const b of data){const f=b^r.shift();r.push(0);div.forEach((c,i)=>r[i]^=qrMul(c,f))}return r}
/* the modules, true for dark, of `text`; null when it is too long for any version */
function qrMatrix(text){
  const bytes=[...new TextEncoder().encode(String(text))];
  let v=1;for(;v<=40;v++)if(4+(v<10?8:16)+8*bytes.length<=qrDataCodewords(v)*8)break;
  if(v>40)return null;
  const bits=[],put=(x,n)=>{for(let i=n-1;i>=0;i--)bits.push((x>>>i)&1)};
  put(4,4);put(bytes.length,v<10?8:16);bytes.forEach(b=>put(b,8));
  const cap=qrDataCodewords(v)*8;put(0,Math.min(4,cap-bits.length));put(0,(8-bits.length%8)%8);
  for(let p=0xEC;bits.length<cap;p^=0xEC^0x11)put(p,8);
  const data=[];for(let i=0;i<bits.length;i+=8)data.push(bits.slice(i,i+8).reduce((a,b)=>a*2+b,0));
  const nb=QR_BLOCKS[v],el=QR_ECC[v],raw=Math.floor(qrRawModules(v)/8),ns=nb-raw%nb,sl=Math.floor(raw/nb),div=qrDivisor(el),blocks=[];
  for(let i=0,k=0;i<nb;i++){const d=data.slice(k,k+sl-el+(i<ns?0:1));k+=d.length;const e=qrRemainder(d,div);if(i<ns)d.push(0);blocks.push(d.concat(e))}
  const all=[];for(let i=0;i<blocks[0].length;i++)blocks.forEach((b,j)=>{if(i!==sl-el||j>=ns)all.push(b[i])});
  const n=v*4+17,m=[...Array(n)].map(()=>new Array(n).fill(false)),fn=[...Array(n)].map(()=>new Array(n).fill(false));
  const set=(x,y,d)=>{m[y][x]=d;fn[y][x]=true};
  for(let i=0;i<n;i++){set(6,i,i%2===0);set(i,6,i%2===0)}
  const finder=(x,y)=>{for(let dy=-4;dy<=4;dy++)for(let dx=-4;dx<=4;dx++){const d=Math.max(Math.abs(dx),Math.abs(dy)),xx=x+dx,yy=y+dy;if(xx>=0&&xx<n&&yy>=0&&yy<n)set(xx,yy,d!==2&&d!==4)}};
  finder(3,3);finder(n-4,3);finder(3,n-4);
  const al=[];if(v>1){const c=Math.floor(v/7)+2,step=Math.floor((v*8+c*3+5)/(c*4-4))*2;al.push(6);for(let i=c-1,p=n-7;i>0;i--,p-=step)al.splice(1,0,p)}
  al.forEach((x,i)=>al.forEach((y,j)=>{if(!(i===0&&j===0||i===0&&j===al.length-1||i===al.length-1&&j===0))for(let dy=-2;dy<=2;dy++)for(let dx=-2;dx<=2;dx++)set(x+dx,y+dy,Math.max(Math.abs(dx),Math.abs(dy))!==1)}));
  const format=mask=>{const d=(0<<3)|mask;let r=d;for(let i=0;i<10;i++)r=(r<<1)^((r>>>9)*0x537);const b=((d<<10)|r)^0x5412,g=i=>((b>>>i)&1)!==0;
    for(let i=0;i<=5;i++)set(8,i,g(i));set(8,7,g(6));set(8,8,g(7));set(7,8,g(8));for(let i=9;i<15;i++)set(14-i,8,g(i));
    for(let i=0;i<8;i++)set(n-1-i,8,g(i));for(let i=8;i<15;i++)set(8,n-15+i,g(i));set(8,n-8,true)};
  format(0);
  if(v>=7){let r=v;for(let i=0;i<12;i++)r=(r<<1)^((r>>>11)*0x1F25);const b=v<<12|r;
    for(let i=0;i<18;i++){const d=((b>>>i)&1)!==0,a=n-11+i%3,c=Math.floor(i/3);set(a,c,d);set(c,a,d)}}
  let i=0;for(let right=n-1;right>=1;right-=2){if(right===6)right=5;
    for(let vert=0;vert<n;vert++)for(let j=0;j<2;j++){const x=right-j,up=((right+1)&2)===0,y=up?n-1-vert:vert;
      if(!fn[y][x]&&i<all.length*8){m[y][x]=((all[i>>>3]>>>(7-(i&7)))&1)!==0;i++}}}
  // mask 0 always: every reader takes any mask, and the code stays the same for the same link
  for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(!fn[y][x]&&(x+y)%2===0)m[y][x]=!m[y][x];
  return m;
}
/* the SVG of a QR code, with its quiet zone of four modules */
function qrSVG(text,label){const m=qrMatrix(text);if(!m)return '';const n=m.length,s=n+8;let d='';
  m.forEach((row,y)=>row.forEach((on,x)=>{if(on)d+=`M${x+4} ${y+4}h1v1h-1z`}));
  return `<svg class="qr" viewBox="0 0 ${s} ${s}" role="img" aria-label="${String(label||'QR code').replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';')}" shape-rendering="crispEdges"><rect width="${s}" height="${s}" fill="#fff"/><path d="${d}" fill="#000"/></svg>`}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{qrMatrix,qrSVG});
