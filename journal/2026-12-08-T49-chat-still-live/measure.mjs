// T49: open old chats on the live run page in headless Chromium at phone size and sample layout for shifts.
// usage: node measure.mjs <cdp-port> <url> <width>
const [port, url, width] = process.argv.slice(2);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const tabs = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const ws = new WebSocket(tabs.find(t => t.type === 'page').webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const wait = {};
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && wait[d.id]) { wait[d.id](d); delete wait[d.id]; } };
const send = (method, params = {}) => new Promise(r => { const i = ++id; wait[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async e => (await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })).result?.result?.value;
await send('Emulation.setDeviceMetricsOverride', { width: +width, height: 844, deviceScaleFactor: 3, mobile: +width < 500 });
await send('Emulation.setTouchEmulationEnabled', { enabled: +width < 500 });
await send('Page.enable');
await send('Page.navigate', { url });
await sleep(5000);
const names = await ev(`JSON.stringify(chats().map(c=>c.name))`);
console.log('chats', names);
const list = JSON.parse(names || '[]');
const probe = `(()=>{const r=s=>{const e=typeof s==='string'?document.querySelector(s):s;if(!e)return null;const b=e.getBoundingClientRect();return Math.round(b.top)+'/'+Math.round(b.height)};
 const f=document.querySelector('iframe');return JSON.stringify({dock:r('#dock'),frame:f?r(f):null,thread:S.thread,drawn:!!FD.drawn})})()`;
for (const pass of [1, 2]) for (const n of list.slice(3, 6)) {
  await ev(`open(${JSON.stringify(n)})`);
  const seen = []; const t0 = Date.now();
  while (Date.now() - t0 < 9000) { seen.push([Date.now() - t0, await ev(probe)]); await sleep(50); }
  const shifts = []; let prev = null;
  for (const [t, v] of seen) { const o = JSON.parse(v); const k = o.dock + ' ' + o.frame; if (prev !== null && k !== prev) shifts.push(`${t}ms ${prev} -> ${k} drawn=${o.drawn}`); prev = k; }
  console.log(`pass ${pass} chat ${n}: first ${seen[0][1]}; changes: ${shifts.length}`); for (const s of shifts) console.log('   ', s);
  await send('Page.captureScreenshot', { format: 'png' }).then(r => r.result && import('node:fs').then(fs => fs.writeFileSync(`shot-${width}-${pass}-${list.indexOf(n)}.png`, Buffer.from(r.result.data, 'base64'))));
}
process.exit(0);
