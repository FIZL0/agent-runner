#!/usr/bin/env python3
"""B1136: serve the run page on a fake idle run whose ready tasks were all tried, for `run shot` (#status)."""
import json
import sys
import tempfile
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tests'))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from _ui_model import fake_run, NOW  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402

d = tempfile.mkdtemp()
fake_run(Path(d))
S.C.notes('STATE').write_text(json.dumps({'state': '2 slots', 'slots': 2, 'running': {}, 'merging': [],
                                          'tried': ['F1', 'T7']}), encoding='utf-8')
srv = W.serve('tok', 0, '127.0.0.1', snap=lambda: U.snapshot(up=True, links={}))
print(f'http://127.0.0.1:{srv.server_address[1]}/?t=tok#status', flush=True)
time.sleep(int(sys.argv[1]) if len(sys.argv) > 1 else 120)
