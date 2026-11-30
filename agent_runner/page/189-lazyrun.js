/* F484a: the terminal UI main run keys, from the run controls list: each presses its button, as the Run card does */
const LAZY_RUN_KEYS=['+','-','P','G','S'];
const lazyCtl=k=>lazyPress(`[data-ctl="${k}"]:not([data-tid]),[data-ctl="${k}"][data-tid=""]`,k.startsWith('release')?'3':'1');
/* FIX6: the run keys (and R) work only while the Work page (view 'plan') is shown, so a stray key elsewhere cannot pause the run */
const lazyOnWork=()=>'plan'===S.view&&!S.thread;
function lazyRunKey(k){
  if(!lazyOnWork())return toast(`${k}: on the Work page`);
  const c=controlsOf('run').find(x=>x.tui===k);
  if(!c||!((S.snap&&S.snap.shown)||[]).includes(c.key))return toast(`${k}: not now`,true);
  lazyCtl(c.key);
}
/* BUG6: the first look and key bar, once 189-lazybar.js's LAZY_BAR is set (this file comes after it) */
uiApply();
