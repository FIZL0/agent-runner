#!/usr/bin/env python3
"""B1152: the Tools page asks the run again once when its first read of /tools fails before any answer (a headless
chromium drops a fetch made while the page is still starting), and says "Could not reach" only when the second fails too.

    python3 tests/test_web_tools_retry.py        (node; a few seconds)
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from _check import check, eq, report

PAGE = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page' / '130-tools.js'

DRIVER = r"""
const src = require('fs').readFileSync(process.argv[2], 'utf8');
const body = src.slice(src.indexOf('async function loadTools'), src.indexOf('\nsetInterval', src.indexOf('async function loadTools')));
const fails = Number(process.argv[3]);
let calls = 0;
const S = {view: 'other'}, tq = p => p, render = () => {}, toolSpot = () => {}, oldRun = () => false, plainOut = (j, d) => d;
const fetch = async () => { calls++; if (calls <= fails) throw new TypeError('Failed to fetch');
  return {ok: true, json: async () => ({ok: true, tools: []})} };
const setTimeout = (f, ms) => global.setTimeout(f, 1);
eval(body);
loadTools().then(() => console.log(JSON.stringify({calls, err: S.toolErr, tools: !!S.tools})));
"""


def run(fails: int) -> dict:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'driver.js'
        p.write_text(DRIVER)
        r = subprocess.run(['node', str(p), str(PAGE), str(fails)], capture_output=True, text=True, timeout=60)
        check(r.returncode == 0, 'node runs loadTools', r.stderr[-800:])
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}


def checks() -> None:
    if not shutil.which('node'):
        print('no node: skipped')
        return
    got = run(0)
    eq(got.get('calls'), 1, 'a good first read asks once')
    eq(got.get('tools'), True, 'and shows the tools')
    got = run(1)
    eq(got.get('err'), '', 'one dropped read is asked again, with no error shown')
    eq(got.get('tools'), True, 'and the tools show after the second read')
    eq(got.get('calls'), 2, 'two reads in all')
    got = run(5)
    eq(got.get('err'), 'Could not reach the run page to read the tools.', 'a run that never answers still says so')
    check(got.get('calls', 0) <= 2, 'and it is asked at most twice per load', got)


def main() -> int:
    return report([checks])


if __name__ == '__main__':
    sys.exit(main())
