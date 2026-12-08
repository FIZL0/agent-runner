/* --- F671: one quiet note under Devices, on the run page and Runner Home: 'View it from anywhere with Tailscale' and
   how to turn it on, only while GET https-offer says the page has no Tailscale https link (setup never asks) ------- */
const HO={d:null,loading:false};
async function hoLoad(){
  if(HO.loading)return;HO.loading=true;
  try{const r=await fetch(tq('https-offer'));HO.d=await r.json()}catch(e){HO.d={offer:false}}
  HO.loading=false;render(true);
}
function httpsOfferHTML(){
  if(HO.d===null){if(!HO.loading)setTimeout(hoLoad,0);return ''}
  if(!HO.d.offer)return '';
  return card(`<b>View it from anywhere with Tailscale</b><div class="small">${md(HO.d.how||'')}</div>`,'','data-k="httpsoffer"');
}
