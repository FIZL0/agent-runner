"""B1297a: `run ask` and `done --blocked "DECIDE: ..."` refuse a question with no answer options (2 to 4, exactly
one recommended, in the bracket or the ask file), and `--own-words` lets one through."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests._check import FAILED  # noqa: E402
from tests._check import check as _check  # noqa: E402


def check(what, ok):
    _check(bool(ok), what)


from agent_runner import asks, config, tools  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='ask-options-'))
f = tmp / 'B1.json'
R = asks.options_refusal

# DECIDE lines for done --blocked
check('DECIDE with no options is refused', R('DECIDE: Keep the old page?', f, 'done') is not None)
check('the refusal says how to add them',
      'exactly one recommended' in (R('DECIDE: Keep the old page?', f, 'done') or '') and '--own-words' in
      (R('DECIDE: Keep the old page?', f, 'done') or ''))
check('a good bracket passes', R('DECIDE: Keep the old page? [Keep it (recommended) / Remove it]', f, 'done') is None)
check('no recommended is refused', R('DECIDE: Keep the old page? [Keep it / Remove it]', f, 'done') is not None)
check('two recommended is refused',
      R('DECIDE: Keep? [Keep it (recommended) / Remove it (recommended)]', f, 'done') is not None)
check('five options is refused', R('DECIDE: Which? [A (recommended) / B / C / D / E]', f, 'done') is not None)
check('the flag lets through', R('DECIDE: What should the app be called?', f, 'done', own_words=True) is None)
check('a sheet holds the choice', R('DECIDE: Settings ready', f, 'done', has_sheet=True) is None)
check('a page link holds the choice', R('DECIDE: Pick a look https://claude.ai/x', f, 'done') is None)
check('a BLOCKED is not a choice', R('BLOCKED: Log in to Cloudflare again', f, 'done') is None)
f.write_text(json.dumps({'options': [{'name': 'Keep it', 'rec': True}, {'name': 'Remove it'}]}))
check('the ask file\'s options pass', R('DECIDE: Keep the old page?', f, 'done') is None)
f.unlink()

# run ask
os.environ['AGENT_RUNNER_SLOT'] = '1'
ended = []
tools.task_here = lambda: 'B1'
tools._write_end = lambda kind, tid, q: ended.append(q)
asks.ask_file = lambda tid, c=None: f
config.cfg = lambda: None
check('ask with no options is refused', tools.cmd_ask(['Which name should the page use?']) == 2 and not ended)
f.write_text(json.dumps({'options': [{'name': 'Home', 'rec': True}, {'name': 'Start'}]}))
check('a good ask is asked', tools.cmd_ask(['Which name should the page use? I recommend Home']) == 0 and ended)
f.unlink()
ended.clear()
check('ask --own-words is asked', tools.cmd_ask(['What is the shop\'s name?', '--own-words']) == 0 and ended)

sys.exit(1 if FAILED else 0)
