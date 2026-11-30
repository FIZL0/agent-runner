/* F525a: first setup asks once who can open the run page; the answer is kept on the run's machine */
const ACCESS_WORDS={everyone:'Anyone on the network',here:'Only this machine',invited:'Invited devices only'};
function accessAsk(){
  if(HOME_PAGE)return;
  fetch(tq('access')).then(r=>r.ok?r.json():null).then(j=>{
    if(!j||!j.ask||document.getElementById('access-ask'))return;
    const box=document.createElement('div');box.id='access-ask';box.className='card';box.setAttribute('role','dialog');
    box.innerHTML='<b>Who can open the run page?</b><span>This machine can always open it. Settings can change it.</span><div class="btns">'+
      j.modes.map(m=>'<button class="btn'+(m==='here'?' pri':'')+'" data-mode="'+m+'">'+ACCESS_WORDS[m]+'</button>').join('')+'</div>';
    box.addEventListener('click',e=>{const m=e.target.dataset&&e.target.dataset.mode;if(!m)return;
      fetch(tq('access'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mode:m})}).then(()=>box.remove()).catch(()=>{})});
    document.body.appendChild(box);
  }).catch(()=>{});
}
accessAsk();
