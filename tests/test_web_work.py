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
    check("['plan','Work']" in NAVJS and "const NAV_TOP=['home','needs','plan','goals','concepts']" in NAVJS, 'F686: Work stands for Running now, Up next and Done in the sidebar')
    check("const WORK_ELSEWHERE=['goals','scheduled','parked','landed']" in WORK and "const WORK_RAIL=['scheduled','landed','parked']" in WORK, 'F691: Goals has its own row; Scheduled, Done and On hold stand in the right-hand column')
    adds = WORK[WORK.index('const workAddRow'):]
    adds = adds[:adds.index('\n')]
    check(all(s in adds for s in ('data-about="new"', 'data-about="newconcept"', 'data-watch="open"', 'data-goal="open"')), 'F691: the add row: Task, Concept, Watcher, Goal')
    check("secs.filter(x=>x[0]===cur)" in body and 'last=land.slice(0,DONE_LAST)' in body and 'data-view="history">Show all done' in body,
          'F686: one section at a time; Done shows the last three and a link to all')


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
    check("S.workJump)?S.workJump:nowRows?'now':'upnext'" in WORK and 'aria-current' in WORK, 'UX1: the pressed jump pill is marked (F686: the shown section)')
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


if __name__ == '__main__':
    raise SystemExit(report([test_order, test_up_next, test_folds_and_jump, test_releases_in_up_next_and_scroll_spy, test_slot_badge_and_keys_f686]))
