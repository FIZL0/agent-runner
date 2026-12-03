"""F606b: Home's Goals section (agent_runner/web_goal.py, agent_runner/page/079-home-goal.*)."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from _check import FAILED, check, eq

from agent_runner import goal
from agent_runner import state as S
from agent_runner import ui_model as U
from agent_runner import web as W  # noqa: F401  its import registers the actions
from agent_runner import web_goal as WG

check('goal_new' in U.ACTIONS and 'goal_list' in U.ACTIONS, 'actions registered')
check('goal_new' not in W.WEB_REFUSED and 'goal_list' not in W.WEB_REFUSED, 'allowed on the web')

with tempfile.TemporaryDirectory() as d:
    old = S.C
    S.C = SimpleNamespace(notes=lambda *p: Path(d).joinpath(*p), done=Path(d) / 'DONE.md', todo=Path(d) / 'TODO.md')
    try:
        eq(WG.goal_new('  ')['ok'], False, 'empty text refused')
        eq(WG.goal_list()['goals'], [], 'no goals')
        r = WG.goal_new('Make the app faster')
        check(r['ok'] and r['out'] == 'Goal G1 started', 'started')
        Path(d, 'TODO.md').write_text('# T\n\n- [ ] **F9** Cache the list | files: a.py\n')
        goal.mark(Path(d), 'G1', task='F9')
        gs = WG.goal_list()['goals']
        eq([g['id'] for g in gs], ['G1'], 'listed')
        eq(gs[0]['tasks'][0]['id'], 'F9', 'its task')
        check('Cache the list' in gs[0]['tasks'][0]['title'], 'task title')
        goal.mark(Path(d), 'G1', state='met')
        eq(WG.goal_list()['goals'], [], 'met goal not listed')
    finally:
        S.C = old

page = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'
js = (page / '079-home-goal.js').read_text()
check('goalHTML' in (page / '090-chats.js').read_text(), 'Home draws Goals')
check("'goal_new'" in js and "tq('goals')" in js, 'page uses goal_new and GET /goals')
# F621: + Goal stands where work is added, not low on Home
chats = (page / '090-chats.js').read_text()
chips = chats[chats.index('function homeChips'):]
chips = chips[:chips.index('\n}')]
check('data-about="new"' in chips and 'data-goal="open"' in chips, 'Home chips: Add a task and + Goal')
home = chats[chats.index('${homeChips()}'):]
home = home[:home.index('</div>`')]
check(home.index('goalFormHTML') < home.index('needsSec'), 'goal box under the chips')
check(home.index('needsSec') < home.index('goalHTML'), 'goals listed after Needs you')
check('data-goal="open"' not in js[js.index('function goalHTML'):], 'no big Goal button in the list')
work = (page / '145-work.js').read_text()
head = work[work.index('const workAddBtns'):]
head = head[:head.index('\n')]
check('data-about="new"' in head and 'data-goal="open"' in head and 'data-workfold' not in head, 'Up next head: + Task, + Goal, outside the fold')
fold = work[work.index('function workFold'):]
fold = fold[:fold.index('\n}')]
check(fold.index('</button>') < fold.index('workAddBtns()') and "k==='upnext'" in fold, 'buttons after the fold button, Up next only')
check('goals:1' in work and "['goals','Goals',gs.length,card(gs.map(goalRow)" in work, 'Work: Goals section, open by default, rows by goalRow')
check('Goals' in (Path(__file__).resolve().parent.parent / 'docs' / 'STYLE.md').read_text(), 'STYLE rule')
sys.exit(1 if FAILED else 0)
