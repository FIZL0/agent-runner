"""B1089: with another device open under Devices, the drawer's projects are links into that device's Home.

    python3 tests/test_device_projects.py
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from _check import check, eq, report

from agent_runner import vitals as V
from agent_runner import web as W
from _web import in_tmp

DRIVER = r"""
const page = require('fs').readFileSync(process.argv[2], 'utf8').replace(/\r\n/g, '\n');
const cut = (a, b) => page.slice(page.indexOf(a), page.indexOf(b, page.indexOf(a)));
const H = {projects: [], tab: 'devices', dev: 'peer1', alerts: []};
let HKEY = '', HB = '/', T = 'HT', I = {}, S = {snap: {}};
const esc = s => String(s), render = () => {}, atAll = () => true, devOn = () => H.dev, devName = () => 'Peer';
const PGROUPS = [['running', 'Running'], ['off', 'Off']], homeNeeds = () => 0, meRow = () => '', rowsNow = () => [];
const projectNow = p => p, switcherRows = l => l.map(p => ({key: p.key, name: p.name, group: 'running', said: 'running'}));
const projectLink = (base, key, t) => base + 'p/' + encodeURIComponent(key) + '/?t=' + encodeURIComponent(t || '');
const tq = u => u, fetch = async u => ({json: async () => ({ok: true, machine: 'peer', home: 'http://10.0.0.2:8770/', t: 'PT', projects: [{key: 'alpha', name: 'Alpha'}]})});
eval([cut('const DS=', 'const devListed'), cut('function allSide()', '/* a project with no run up')].join('\n').replace(/^const /gm, 'var '));
allSide();
setTimeout(() => { const h = allSide(); console.log(JSON.stringify({links: [...h.matchAll(/<a [^>]*href="([^"]*)"[^>]*>/g)].map(m => m[1]), names: h.includes('Alpha')})) }, 10);
"""


def test_drawer_links(tmp: Path) -> None:
    (tmp / 'page.html').write_bytes(W.page_html())
    (tmp / 'd.js').write_text(DRIVER, encoding='utf-8')
    r = subprocess.run(['node', str(tmp / 'd.js'), str(tmp / 'page.html')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    check(r.returncode == 0, 'node runs the page script', r.stderr[-800:])
    o = json.loads(r.stdout)
    eq(o['names'], True, "the other device's project is listed")
    eq(o['links'], ['http://10.0.0.2:8770/p/alpha/?t=PT'], "its row opens it on that device's Home")


def test_proxy_gives_home(tmp: Path) -> None:
    v = V.Vitals(lambda: [], None, tailscale=False, usage=lambda: {})
    v.peer = lambda pid: ('http://10.0.0.2:8770', 'PT') if pid == 'p1' else None
    old = V.fetch_json
    V.fetch_json = lambda url, data=None, timeout=0: (200, {'ok': True, 'projects': [{'key': 'alpha'}]})
    try:
        code, d, _ = v.handle('GET', '/dev/p1/projects', {}, b'')
    finally:
        V.fetch_json = old
    eq((code, d.get('home'), d.get('t')), (200, 'http://10.0.0.2:8770/', 'PT'), "a peer's projects say where its Home is")


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_drawer_links), in_tmp(test_proxy_gives_home)]))
