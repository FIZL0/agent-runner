import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import app_user_cost as K, brief

bad = []
def ok(c, m):
    print(('ok  ' if c else 'FAIL') + ' ' + m)
    c or bad.append(m)

cfg = {'start': 's', 'shot': 'x', 'stop': 'y', 'tokens': 100_000}
ls = ['## Tasks', '- [ ] **F1** (app use) try search', '- [ ] **F2** plain work']
ok(K.is_pass('F1', ls) and not K.is_pass('F2', ls), 'an (app use) task is a pass')
ok(K.caps((0, 0), 100_000) == (100_000, 0), 'app cap alone')
ok(K.caps((50_000, 3), 100_000) == (50_000, 3), 'never past the run caps')
ok(K.caps((500_000, 0), 100_000) == (100_000, 0), 'app cap lower')
caps, why, stop, then = K.budget('F1', (500_000, 0), 120_000, 1.0, cfg, ls)
ok(caps == (100_000, 0) and '[app_user] tokens' in why and stop is K.STOP, 'past the app cap: told to stop')
ok('Tokens: <spent> of <cap>' in stop and 'stop command' in stop and '--did' in stop, 'stop asks for the line')
caps, why, _, _ = K.budget('F1', (500_000, 0), 90_000, 1.0, cfg, ls)
ok(not why, 'under the cap: goes on')
from types import SimpleNamespace
from agent_runner import state as S
S.C = SimpleNamespace(run={}, todo=Path('/nonexistent'), file=None)
caps, why, stop, _ = K.budget('F2', (500_000, 0), 120_000, 1.0, cfg, ls)
ok(caps == (500_000, 0) and not why and stop is brief.BUDGET_STOP, 'other tasks keep their own caps')
caps, why, _, _ = K.budget('F1', (500_000, 0), 120_000, 1.0, None, ls)
ok(caps == (500_000, 0) and not why, 'no [app_user] block: the run caps alone')
ok(K.cap_text(cfg).startswith('One agent') and '100,000' in K.cap_text(cfg) and K.cap_text(None) == '', 'brief text')
ok(K.spent('report\nTokens: 312,000 of 400,000\n') == (312_000, 400_000), 'line read')
ok(K.spent('Tokens: 1.2m of 400k') == (1_200_000, 400_000), 'k and m read')
ok(K.spent('nothing') is None and K.history_line('nothing') == '', 'no line')
ok(K.history_line('Tokens: 312000 of 400000') == 'Tokens: 312,000 of 400,000', 'History line')
ok(K.history_line('Tokens: 450000 of 400000').endswith('(past its cap)'), 'History says past its cap')
sys.exit(1 if bad else 0)
