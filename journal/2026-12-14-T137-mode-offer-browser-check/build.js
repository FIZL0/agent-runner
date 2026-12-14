// T137: renders the Behaviour tab's mode offer (modeOfferHTML) for each mode with the page's CSS, for a headless shot.
const fs = require('fs'), path = require('path');
const P = path.join(__dirname, '../../agent_runner/page');
const logic = fs.readFileSync(path.join(P, '084-walk.logic.js'), 'utf8');
const walk = fs.readFileSync(path.join(P, '065-walk.js'), 'utf8');
const fn = walk.slice(walk.indexOf('function modeOfferHTML'));
const body = fn.slice(0, fn.indexOf('\n}\n') + 2);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const settingId = k => k.id;
const mk = new Function('esc', 'settingId', logic + '\n' + body + '\nreturn {modeOfferHTML, WALK_MODES};')(esc, settingId);
const css = fs.readdirSync(P).filter(f => f.endsWith('.css')).sort().map(f => fs.readFileSync(path.join(P, f), 'utf8')).join('\n');
const hand = [{id: 'run.approve', source: 'runner.toml'}];
const parts = mk.WALK_MODES.map(m => `<h3>${m.mode}</h3>` + mk.modeOfferHTML(m.mode, hand)).join('');
fs.writeFileSync(path.join(__dirname, 'offer.html'), `<!doctype html><html><head><meta name="viewport" content="width=device-width"><style>${css}</style></head><body><main class="wrap">${parts}</main></body></html>`);
console.log(mk.WALK_MODES.map(m => m.mode).join(' '));
