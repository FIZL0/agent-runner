#!/usr/bin/env python3
"""F629: the Goals tab in the run page's left rail: goals listed with their state, each with a chat about it."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _check import check, eq, report  # noqa: E402
from _web import in_tmp, logic_js  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner import web_goal as WG  # noqa: E402


def test_endpoints_f629(tmp: Path) -> None:
    for a in ('goal_new', 'goal_list', 'goal_pause', 'goal_resume', 'goal_delete'):
        check(a in U.ACTIONS and a not in W.WEB_REFUSED, f'{a} is an action the web takes')
    old = S.C
    S.C = SimpleNamespace(notes=lambda *p: tmp.joinpath(*p), done=tmp / 'DONE.md', todo=tmp / 'TODO.md')
    try:
        WG.goal_new('Make the app faster')
        g = WG.goal_list()['goals'][0]
        eq(g['state'], 'open', 'listed with its state')
        check('goal G1' in g['lead'] and 'Make the app faster' in g['lead'], 'the lead names the goal')
        check(str(tmp) in g['lead'] and 'split' in g['lead'], 'the lead says how to change it')
        WG.goal_pause('G1')
        eq(WG.goal_list()['goals'][0]['state'], 'paused', 'paused from the tab')
        WG.goal_resume('G1')
        eq(WG.goal_list()['goals'][0]['state'], 'open', 'resumed')
        check(WG.goal_delete('G1')['ok'], 'deleted')
        eq(WG.goal_list()['goals'], [], 'gone from the tab')
    finally:
        S.C = old


def test_page_f629(tmp: Path) -> None:
    page = W.PAGE.read_text(encoding='utf-8')
    check("['goals','Goals']" in page, 'Goals tab in the left rail')
    check('goals:()=>goalsHTML()' in page and "data-goal=\"chat\"" in page, 'the tab draws goals, each with Chat')
    if not shutil.which('node'):
        return
    ctx = {'kind': 'goal', 'id': 'G1', 'title': 'Faster', 'lead': 'About goal G1 ("Faster")'}
    got = logic_js([['compose', ctx, 'Split it in two', []], ['sendReq', ctx, '', 'x'], ['ctxKey', ctx]])
    eq(got[0], 'About goal G1 ("Faster")\n\nSplit it in two', 'the message starts with which goal')
    eq(got[1], {'name': 'new_control', 'args': {'ask': 'x'}}, 'reaches a new control session')
    eq(got[2], '+goal:G1', 'one chat view per goal')


def test_work_side_f690() -> None:
    """F690: Work's side panel: Goals, then Watchers, each only when it has rows."""
    import json
    import re
    import subprocess
    page = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'
    js_src = (page / '079-home-goal.js').read_text(encoding='utf-8')
    work = (page / '145-work.js').read_text(encoding='utf-8')
    check('<div class="workmain">${side}<div class="worksecs">' in work, 'the panel comes before the sections (on top on a phone)')
    if not shutil.which('node'):
        print('  (no node here: not run)')
        return
    fn = re.search(r"function workSideHTML\(more=''\)\{.*?\n\}\n", js_src, re.S).group(0)
    stub = ("const esc=s=>String(s);const card=(h,c,a)=>`<div class=\"card\" ${a}>${h}</div>`;"
            "let G=[],WS=[];const goalRows=()=>G,watcherRows=()=>WS,goalRow=g=>`<g>${g.t}</g>`,watcherRow=w=>`<w>${w.text}</w>`;")
    js = stub + fn + ("const a=workSideHTML();G=[{t:'g1'}];const b=workSideHTML();WS=[{text:'w1'}];const c=workSideHTML();G=[];const d=workSideHTML();const e=workSideHTML('<r>');"
                      "console.log(JSON.stringify([a,b,c,d,e]))")
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    a, b, c, d, e = json.loads(r.stdout)
    check(e.startswith('<aside') and '<r>' in e, 'F691: the rail sections alone still draw the column')
    eq(a, '', 'nothing when no goals and no watchers')
    check('Goals · 1' in b and 'Watchers ·' not in b, 'Goals alone')
    check(c.index('Goals · 1') < c.index('Watchers · 1') and '<w>w1</w>' in c, 'Goals, then Watchers')
    check('Goals ·' not in d and 'Watchers · 1' in d, 'Watchers alone')


def _in_tmp(f):
    return in_tmp(f)


if __name__ == '__main__':
    raise SystemExit(report([_in_tmp(test_endpoints_f629), _in_tmp(test_page_f629), test_work_side_f690]))
