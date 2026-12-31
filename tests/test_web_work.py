"""F476: the run page's Work page (agent_runner/page/145-work.js): Status, Plan and History as one timeline."""
import json
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report

ROOT = Path(__file__).resolve().parent.parent
WORK = (ROOT / 'agent_runner' / 'page' / '145-work.js').read_text(encoding='utf-8')
NAVJS = (ROOT / 'agent_runner' / 'page' / '030-shared.logic.js').read_text(encoding='utf-8')


def test_order() -> None:
    """The sections' pills stand in order: the run, Running, Up next, On hold, Done (F686, concept K44 B)."""
    body = WORK[WORK.index('function workHTML'):]
    at = [body.index(s) for s in ("['now','Running'", "['upnext','Up next'", "['parked','On hold'", "['landed','Done'")]
    eq('Run log' in body, False, 'no Run log section')
    eq(at, sorted(at), 'in timeline order')
    check(body.index('controlsCard()') < body.index('<div class="worksecs">'), 'the run first')
    check("['plan','Work']" in NAVJS and "const NAV_TOP=['home','needs','review','plan','goals','concepts']" in NAVJS, 'F686: Work stands for Running now, Up next and Done in the sidebar')
    check("const WORK_ELSEWHERE=['goals','scheduled','followups','parked','landed']" in WORK and "const WORK_RAIL=['landed','parked','scheduled','followups']" in WORK and 'sideneeds' not in WORK and "workList('needs'" not in WORK, 'F714: no Needs you box on Work; Done, On hold and Scheduled stand in the second row')
    adds = WORK[WORK.index('const workAddRow'):]
    adds = adds[:adds.index('\n')]
    check(all(s in adds for s in ('data-about="new"', 'data-about="newconcept"', 'data-watch="open"', 'data-goal="open"')), 'F691: the add row: Task, Concept, Watcher, Goal')
    check("' workoff'" not in body and "workList('landed'" in body and "workList('parked'" in body,
          'F696: every section drawn, the unpicked ones hidden on a phone; Done, Needs you and On hold are lists with Show all')


def test_lists_f696() -> None:
    """F696: a list shows 5 rows, Show all shows 15 in place, then the full list with a search; folds are kept."""
    if not shutil.which('node'):
        print('  (no node here: not run)')
        return
    m = WORK[WORK.index('const WORK_FEW'):WORK.index("window.addEventListener('click'")]
    js = ("const S={};const esc=x=>String(x);" + m + "const rows=[...Array(20)].map((_,i)=>'<b>row'+i+'</b>');"
          "const n=h=>(h.match(/class=\"workrow\"/g)||[]).length;const o=[];"
          "o.push(n(workList('d',rows)),/Show all · 20/.test(workList('d',rows)));S.workMore={d:1};"
          "o.push(n(workList('d',rows)),/Open the full list/.test(workList('d',rows)));S.workMore={d:2};"
          "o.push(n(workList('d',rows)),/data-worksearch/.test(workList('d',rows)));S.workFind={d:'row1'};"
          "o.push(n(workList('d',rows)));S.workMore={};o.push(/data-workmore/.test(workList('d',rows.slice(0,4))));"
          "console.log(JSON.stringify(o))")
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    eq(json.loads(r.stdout or 'null'), [5, True, 15, True, 20, True, 11, False], '5, then 15, then all with a search that filters')
    check("store.set('workOpen'" in WORK and "store.get('workOpen')" in WORK, 'the folds a person set are kept')


def test_on_hold_every_row_f887() -> None:
    """F887: On hold draws all 13 parked rows, the last parked first, no Show all; Done keeps 5 and Show all."""
    if not shutil.which('node'):
        print('  (no node here: not run)')
        return
    m = WORK[WORK.index('const WORK_FEW'):WORK.index("window.addEventListener('click'")]
    line = re.search(r"const parked=.*?;", WORK).group(0)
    js = ("const S={};const esc=x=>String(x);" + m +
          "const pk=[...Array(13)].map((_,i)=>({id:'F'+i})),sh=[],shOb='';"
          "const parkedCard=q=>'<b>'+q.id+'</b>',shelvedCard=parkedCard;" + line +
          "const n=h=>(h.match(/class=\"workrow\"/g)||[]).length;"
          "const d=workList('landed',[...Array(13)].map((_,i)=>'r'+i));"
          "console.log(JSON.stringify([n(parked),parked.indexOf('F12')<parked.indexOf('F0'),/data-workmore/.test(parked),n(d),/Show all/.test(d)]))")
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    eq(json.loads(r.stdout or 'null'), [13, True, False, 5, True], 'On hold all, newest first; Done cut to 5')


def test_up_next() -> None:
    """Up next leaves out what Now shows; a release and the Next release row stay."""
    if not shutil.which('node'):
        print('  (no node here: not run)')
        return
    fn = re.search(r'const workUpNext=.*?;\n', WORK).group(0)
    js = fn + "console.log(JSON.stringify(workUpNext([{id:'F1'},{id:'B2'},{id:'V3',release:{}},{id:'next',placeholder:true}],new Set(['F1','V3','next']))))"
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    eq([q['id'] for q in json.loads(r.stdout)], ['B2', 'V3', 'next'], 'a running task is under Now only')


def test_folds_and_jump() -> None:
    """F487: every section folds (Parked and Run log closed by default) and a jump button opens its section."""
    if not shutil.which('node'):
        print('  (no node here: not run)')
        return
    m = re.search(r'const WORK_OPEN=.*?;\nconst workIsOpen=.*?;\n', WORK, re.S).group(0)
    js = 'const S={workOpen:{now:false}};' + m + "console.log(JSON.stringify(['now','upnext','landed','parked','log'].map(workIsOpen)))"
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    eq(json.loads(r.stdout), [False, True, True, True, False], 'open by default but Run log (F686: On hold shows alone, open); a fold kept')
    check('data-workjump' in WORK and 'class="workjump"' in WORK, 'a jump bar of buttons')
    check("x[0]===pick)?pick:nowRows?'now':'upnext'" in WORK and 'aria-current' in WORK, 'UX1: the pressed jump pill is marked (F686: the shown section)')
    check("WORK_RAIL_JUMP=['landed','parked']" in WORK, "B1058: Done and On hold chips beside Running and Up next")
    css = (Path(__file__).parent.parent / 'agent_runner' / 'page' / '040-plan.css').read_text()
    bar = re.search(r'\.workjump\{[^}]*\}', css).group(0)
    chip = re.search(r'\.workjump \.chip\{[^}]*\}', css).group(0)
    check('background:transparent' in bar and 'padding:0' in bar, 'F517: the jump bar paints no band')
    check('background:var(--bg)' in chip and 'border:1px solid' in chip, 'F517: each pill has its own solid background')


def test_releases_in_up_next_and_scroll_spy() -> None:
    """BUG3: no Releases section or chip; the marked chip follows scroll; a jump lands below the sticky bar."""
    body = WORK[WORK.index('function workHTML'):]
    eq("'Releases'" in body or 'pastrel' in WORK, False, 'no Releases section')
    check("document.addEventListener('scroll'" in WORK and 'function workSpy' in WORK, 'the marked chip follows scroll')
    check('workBarBottom(b,bar)' in WORK, 'a jump lands below the bar where it sticks')



def test_slot_badge_and_keys_f686() -> None:
    """F686: Work's slot count with the run's pause or stop, and the number keys' order."""
    if not shutil.which('node'):
        print('  (no node here: not run)')
        return
    js = (re.search(r'function slotBadge\(.*?\n}\n', NAVJS, re.S).group(0) + re.search(r'const NAV_KEYS=.*?;\nconst navKey=.*?;\n', NAVJS, re.S).group(0)
          + "console.log(JSON.stringify([slotBadge({slots:4},2),slotBadge({slots:4,run:{paused:true}},1),slotBadge({slots:3,run:{stopping:true}},0),"
          "slotBadge({up:false,slots:4},0),slotBadge(null,0),navKey('1'),navKey('2'),navKey('7'),navKey('9')]))")
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    eq(json.loads(r.stdout), ['2/4', '1/4 · paused', '0/3 · stopped', '', '', 'home', 'needs', 'settings', ''], 'badges and keys (F689: Home, then Needs you)')


PHONE_CHIPS = """(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms || 50)), box = document.getElementById('body'), out = {};
  const vis = e => !!e && e.getClientRects().length > 0;
  out.listed = ['work-now', 'work-upnext', 'work-sidelanded', 'work-sideparked'].filter(i => vis(document.getElementById(i)));
  for (const [k, id] of [['upnext', 'work-upnext'], ['landed', 'work-sidelanded'], ['parked', 'work-sideparked'], ['now', 'work-now'], ['upnext', 'work-upnext']]) {
    const c = document.querySelector(`.workjump [data-workjump="${k}"]`);
    if (!c) { out[k] = 'no chip'; continue }
    c.click(); await wait(1200);
    const h = document.getElementById(id), b = box.getBoundingClientRect(), jb = document.querySelector('.workjump').getBoundingClientRect();
    const r = vis(h) ? h.getBoundingClientRect() : null;
    out[k] = r ? (r.top >= jb.bottom - 1 && r.bottom <= b.bottom ? 'in view' : `out of view: ${Math.round(r.top)}`) : 'not shown';
    out[k + 'Others'] = ['work-now', 'work-upnext'].filter(i => vis(document.getElementById(i))).length;
  }
  return JSON.stringify(out);
})()"""


def test_phone_chips_b1091(tmp: Path) -> None:
    """B1091: on a phone every chip's section stands in the list (Up next too, even empty), and each chip scrolls to it."""
    import test_web_work_upnext as U
    from agent_runner import shot as SH
    if not SH.browser():
        print('  (no Chromium here: the page test is skipped)')
        return
    for name, queue in (('full', [{**U.snapshot()['queue'][0], 'id': f'Q{i}'} for i in range(12)]), ('emptyq', [])):
        s = U.snap_with(queue)
        s['sessions'] = [{'name': f's{i}', 'task': f'B9{i}', 'state': 'working', 'title': 'a running task'} for i in range(5)]
        s['lately'] = [{'id': f'L{i}', 'kind': 'landed', 'title': 'landed', 'at': '2026-11-30T10:00:00Z'} for i in range(8)]
        o = U.page(tmp, s, 390, 'b1091' + name, PHONE_CHIPS)
        eq(o['listed'], ['work-now', 'work-upnext', 'work-sidelanded', 'work-sideparked'], f'{name}: every section is in the list')
        for k in ('upnext', 'landed', 'parked', 'now'):
            eq(o[k], 'in view', f'{name}: the {k} chip scrolls its section header into view')
        eq(o['upnextOthers'], 2, f'{name}: Running stays in the list after Up next is tapped')


if __name__ == '__main__':
    from _web import in_tmp
    in_tmp(test_phone_chips_b1091)()
    raise SystemExit(report([test_order, test_up_next, test_folds_and_jump, test_releases_in_up_next_and_scroll_spy, test_slot_badge_and_keys_f686, test_lists_f696, test_on_hold_every_row_f887]))
