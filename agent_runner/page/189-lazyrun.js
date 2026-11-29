/* F484a: the terminal UI main run keys, from the run controls list: each presses its button, as the Run card does */
const LAZY_RUN_KEYS=['+','-','P','G','S'];
const lazyCtl=k=>lazyPress(`[data-ctl="${k}"]:not([data-tid]),[data-ctl="${k}"][data-tid=""]`,k.startsWith('release')?'3':'1');
function lazyRunKey(k){
  const c=controlsOf('run').find(x=>x.tui===k);
  if(!c||!((S.snap&&S.snap.shown)||[]).includes(c.key))return toast(`${k}: not now`,true);
  lazyCtl(c.key);
}
