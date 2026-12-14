/* F666: Settings' Behaviour section: the [run] mode picker (rapid / careful / production) at its top, and under it the
   keys the mode sets, each marked when set by hand (a value of its own, which wins over the mode) */
const BEHAVIOUR_MODES=[['rapid','Rapid','Fewer reviews, faster merges'],['normal','Normal','The defaults: each merge runs the tests'],['careful','Careful','Each task runs its own tests too'],['production','Production','Every task reviewed, full tests, you approve']];
const BEHAVIOUR_KEYS=['run.test','run.affected_tests','run.test_since','run.review','run.review_min_lines','run.approve','git.push_merge','models.sizes'];
const behaviourOwn=id=>id==='run.mode'||BEHAVIOUR_KEYS.includes(id);
/* the mode in view on this tab: a draft or a save on its way first, then the value that wins */
function behaviourMode(k,side){
  const d=(S.draft||{})[setField('run.mode',side)];if(d&&!d.unset&&d.text)return String(d.text);
  const c=setGoing('run.mode',side);if(c&&!c.unset)return String(c.value);
  return String(k.value||k.default||'normal');
}
function behaviourHTML(all){
  const mk=all.find(k=>settingId(k)==='run.mode');if(!mk)return '';
  const side=setTab(), now=behaviourMode(mk,side), ks=BEHAVIOUR_KEYS.map(id=>all.find(k=>settingId(k)===id)).filter(Boolean);
  const pick=`<div class="srow" data-k="setmode"><div class="row setline"><span class="grow setname"><span><b>${esc(mk.name)}</b><span class="small">${esc(mk.hint||mk.desc)}</span></span></span></div>
    <div class="btns setmodes" role="group" aria-label="${esc(mk.name)}">${BEHAVIOUR_MODES.map(([m,l,about])=>`<button class="btn${m===now?' pri':''}" data-setmode="${m}" aria-pressed="${m===now}" title="${esc(about)}">${l}</button>`).join('')}</div>
    <div class="small">${esc((BEHAVIOUR_MODES.find(x=>x[0]===now)||['','',''])[2])}. A key set by hand keeps its own value.</div>${settingBusy('run.mode')}${notSaved(mk,side)}</div>${S.modeOffer&&typeof modeOfferHTML==='function'?modeOfferHTML(S.modeOffer,all):''}`;
  const rows=ks.map(k=>{const r=settingRow(k);return k.source&&k.source!=='default'?r.replace('</b>','</b><span class="tag">set by hand</span>'):r}).join('');
  return `<div class="sec">Behaviour<span class="ln"></span></div>${card(pick+rows,'',`data-k="sett:behaviour"`)}`;
}
function saveMode(m){
  if(!BEHAVIOUR_MODES.some(x=>x[0]===m)||!settingOf('run.mode'))return;
  draftSet('run.mode',setTab(),{text:m});S.modeOffer=m;settingsSave();render(true);  // F667: S.modeOffer shows what the mode recommends
}
