"""T98: the live run's merging rows, as this branch's merge_rows computes them (read only).

    cd /home/rycs/repos/agent-runner && python3 <worktree>/journal/2026-12-12-T98-live-batch-merge/live_rows.py <worktree>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from agent_runner import merge_rows as M  # noqa: E402
from agent_runner import state as S  # noqa: E402

S.share(C=S.cfg(Path.cwd()))  # not S.init(): that writes git config in the main checkout

st = json.loads(Path('.runner/STATE').read_text(encoding='utf-8'))
for r in M.rows(st, {}, lambda sid: '', {}):
    print(r['id'], '| batch:', r['batch'] or '-', '| after:', ','.join(r['after']) or '-', '|', r['step'])
