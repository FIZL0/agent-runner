// usage: node cdp.mjs <script.mjs>  — script exports default async ({send, ev, shot, sleep})
const list = await (await fetch('http://localhost:9333/json')).json();
const pg = list.find(t => t.type === 'page');
const ws = new WebSocket(pg.webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const wait = {};
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && wait[d.id]) { wait[d.id](d); delete wait[d.id]; } };
const send = (method, params = {}) => new Promise(r => { const i = ++id; wait[i] = r; ws.send(JSON.stringify({id: i, method, params})); });
const ev = async (expr) => { const r = await send('Runtime.evaluate', {expression: expr, awaitPromise: true, returnByValue: true}); return r.result?.result?.value ?? r.result; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const fs = await import('fs');
const shot = async f => { const r = await send('Page.captureScreenshot', {format: 'png'}); fs.writeFileSync(f, Buffer.from(r.result.data, 'base64')); };
const mod = await import(process.argv[2] + '?' + Date.now());
await mod.default({send, ev, shot, sleep});
ws.close();
