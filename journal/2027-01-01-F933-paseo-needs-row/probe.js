// F933: open Paseo's web app against the trial daemon, log everything, follow steps.
const { chromium } = require('playwright-core');
(async () => {
  const b = await chromium.launch({ executablePath: '/usr/bin/chromium', args: ['--no-sandbox'] });
  const ctx = await b.newContext({ viewport: { width: Number(process.argv[3] || 1280), height: 900 } });
  const p = await ctx.newPage();
  p.on('console', (m) => { const t = m.text(); if (/plugin|agent-runner|error/i.test(t) || m.type() === 'error') console.log('console', m.type(), t.slice(0, 400)); });
  p.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 400)));
  p.on('websocket', (ws) => {
    ws.on('framereceived', (f) => { const s = String(f.payload); if (s.includes('plugin.catalog')) console.log('WS<', s.slice(0, 600)); });
    ws.on('framesent', (f) => { const s = String(f.payload); if (s.includes('plugin')) console.log('WS>', s.slice(0, 300)); });
  });
  await p.goto(process.argv[2], { waitUntil: 'networkidle', timeout: 60000 }).catch((e) => console.log('goto', e.message));
  await p.waitForTimeout(5000);
  const steps = (process.env.STEPS || '').split('|').filter(Boolean);
  for (const s of steps) {
    const [kind, arg, val] = s.split('~');
    try {
      if (kind === 'click') await p.getByText(arg, { exact: false }).first().click({ timeout: 8000 });
      if (kind === 'exact') await p.getByText(arg, { exact: true }).last().click({ timeout: 8000 });
      if (kind === 'nth') await p.locator('input').nth(Number(arg)).fill(val, { timeout: 8000 });
      if (kind === 'force') await p.getByText(arg, { exact: true }).last().click({ timeout: 8000, force: true });
      if (kind === 'eval') console.log('EVAL', JSON.stringify(await p.evaluate(arg)).slice(0, 2000));
      if (kind === 'xy') await p.mouse.click(Number(arg), Number(val));
      if (kind === 'key') await p.keyboard.press(arg);
      if (kind === 'reload') await p.reload({ waitUntil: 'networkidle' });
      if (kind === 'wait') await p.waitForTimeout(Number(arg));
      if (kind === 'shot') await p.screenshot({ path: arg });
    } catch (e) { console.log('step', s, e.message.split('\n')[0]); }
    await p.waitForTimeout(1500);
  }
  await p.screenshot({ path: process.env.OUT || '/tmp/f922-pw/f933.png' });
  console.log('BODY:', (await p.innerText('body')).slice(0, 1500));
  await b.close();
})();
