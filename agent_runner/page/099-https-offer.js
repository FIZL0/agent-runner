/* --- F671: one quiet note under Devices, on the run page and Runner Home: 'View it from anywhere with Tailscale' and
   how to turn it on, only while GET https-offer says the page has no Tailscale https link (setup never asks) ------- */
const HTSO={d:null,loading:false};
async function hoLoad(){
  if(HTSO.loading)return;HTSO.loading=true;
  try{const r=await fetch(tq('https-offer'));HTSO.d=await r.json()}catch(e){HTSO.d={offer:false}}
  HTSO.loading=false;render(true);
}
function httpsOfferHTML(){
  if(HTSO.d===null){if(!HTSO.loading)setTimeout(hoLoad,0);return ''}
  if(!HTSO.d.offer)return '';
  return card(`<b>View it from anywhere with Tailscale</b><div class="small">${md(HTSO.d.how||'')}</div>`,'','data-k="httpsoffer"');
}
