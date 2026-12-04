// B987: screenshot of the run page through the DevTools protocol (`run shot` hangs on the live page: its
// virtual-time budget never runs out while the page holds its event stream open).
// node cdp_shot.mjs <url> <width> <height> <light|dark> <out.png> [open-goal]
import { spawn } from 'node:child_process';
import { writeFileSync, mkdtempSync } from 'node:fs';
const [url, w, h, mode, out, extra] = process.argv.slice(2);
const port = 9300 + Math.floor(Math.random() * 500);
const prof = mkdtempSync('/tmp/b987cdp-');
const br = spawn('chromium', ['--headless', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
  `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, `--window-size=${w},${h}`, 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const killer = setTimeout(() => { br.kill(); process.exit(2); }, 60000);
let tabs;
for (let i = 0; i < 50; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); break; } catch { await sleep(200); } }
const ws = new WebSocket(tabs.find(t => t.type === 'page').webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const wait = {};
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && wait[d.id]) { wait[d.id](d.result); delete wait[d.id]; } };
const cdp = (method, params = {}) => new Promise(r => { const i = ++id; wait[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
const js = async e => (await cdp('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })).result.value;
await cdp('Emulation.setDeviceMetricsOverride', { width: +w, height: +h, deviceScaleFactor: 1, mobile: +w < 600 });
await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: mode }] });
await cdp('Page.navigate', { url });
await sleep(5000);
await js(`(()=>{const b=[...document.querySelectorAll('button')].find(b=>/Only this machine/.test(b.textContent));if(b)b.click()})()`);
if (extra === 'open-goal') { await js(`document.querySelector('[data-goal="open"]')?.click()`); }
await sleep(1500);
const m = await js(`JSON.stringify({sw:document.documentElement.scrollWidth,iw:innerWidth,over:[...document.querySelectorAll('[data-k="goals"] *,[data-k="goalform"] *,[data-goal]')].filter(e=>e.getBoundingClientRect().right>innerWidth+0.5).map(e=>e.tagName+'.'+e.className).slice(0,10),goals:!!document.querySelector('[data-k="goals"]'),form:!!document.querySelector('[data-goaltext]')})`);
const shot = await cdp('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width: +w, height: await js('document.scrollingElement.scrollHeight'), scale: 1 } });
writeFileSync(out, Buffer.from(shot.data, 'base64'));
console.log(out, m);
clearTimeout(killer); ws.close(); br.kill();
