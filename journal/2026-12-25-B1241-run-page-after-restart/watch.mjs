// B1241 repro: open a run page in headless Chromium and print, each second, its state pill, the lost-connection bar and
// the run-off banner. A line "RELOAD" on stdin reloads the page (a person's refresh).
// Usage: node watch.mjs URL SECONDS PORT
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import readline from 'node:readline';

const [url, secs, port] = [process.argv[2], +process.argv[3], +(process.argv[4] || 9333)];
const dir = mkdtempSync(join(tmpdir(), 'b1241-'));
const chrome = spawn('chromium', ['--headless', '--no-sandbox', '--disable-gpu', `--remote-debugging-port=${port}`,
  `--user-data-dir=${dir}`, '--window-size=390,800', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let tabs;
for (let i = 0; i < 50; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); break } catch (e) { await sleep(200) } }
const ws = new WebSocket(tabs.find(t => t.type === 'page').webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const wait = {};
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && wait[m.id]) { wait[m.id](m); delete wait[m.id] } };
const cdp = (method, params = {}) => new Promise(r => { const i = ++id; wait[i] = r; ws.send(JSON.stringify({ id: i, method, params })) });
await cdp('Page.navigate', { url });
for (const s of (process.argv[5] || '').split(',').filter(Boolean)) setTimeout(() => { console.log('--- reload'); cdp('Page.reload') }, +s * 1000);
const look = `(()=>{const t=s=>{const e=document.querySelector(s);return e&&!e.hidden?e.textContent.trim().slice(0,50):'-'};
  return [t('[data-k="pill"]'),t('#offline'),t('#runoff')].join(' | ')})()`;
const end = Date.now() + secs * 1000;
while (Date.now() < end) {
  const r = await cdp('Runtime.evaluate', { expression: look, returnByValue: true });
  console.log(new Date().toTimeString().slice(0, 8), r.result?.result?.value ?? JSON.stringify(r.result));
  await sleep(1000);
}
chrome.kill(); process.exit(0);
