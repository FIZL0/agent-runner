export default async ({send, ev, shot, sleep}) => {
  const st = () => ev(`JSON.stringify({top:String(getSelection()).slice(0,120), pick: typeof feedPicked=='function'?feedPicked().slice(0,120):null, may: feedPickMay(), fr:(()=>{try{const w=document.querySelector('iframe').contentWindow;return {sel:String(w.getSelection()).slice(0,80), xt: w.term?String(w.term.getSelection()).slice(0,120):'?'}}catch(e){return String(e)}})(), copied: window.__cp||[]})`);
  await ev(`window.__cp=[];document.addEventListener('copy',e=>{__cp.push('top:'+String(getSelection()).slice(0,80))},true);try{const w=document.querySelector('iframe').contentWindow;w.document.addEventListener('copy',e=>{__cp.push('frame:'+String(w.getSelection()).slice(0,80))},true)}catch(e){}; 1`);
  const Y = +process.env.Y || 472;
  const m = (type, x, y, extra={}) => send('Input.dispatchMouseEvent', {type, x, y, button:'left', buttons: type==='mouseReleased'?0:1, clickCount:1, ...extra});
  await send('Input.dispatchMouseEvent', {type:'mouseMoved', x:300, y:Y});
  await m('mousePressed', 300, Y);
  for (let x = 305; x <= 700; x += 25) { await m('mouseMoved', x, Y); await sleep(30); }
  await m('mouseReleased', 700, Y);
  await sleep(500);
  console.log('after drag', await st());
  await shot(process.env.OUT || '/tmp/t47/c.png');
  await send('Input.dispatchKeyEvent', {type:'keyDown', key:'c', code:'KeyC', modifiers:2, windowsVirtualKeyCode:67, commands:['copy']});
  await send('Input.dispatchKeyEvent', {type:'keyUp', key:'c', code:'KeyC', modifiers:2, windowsVirtualKeyCode:67});
  await sleep(500);
  console.log('after ctrl+c', await st());
};
