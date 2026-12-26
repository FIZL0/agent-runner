"""F855: a CONFIRM the runner can check itself is refused with the simulator hint; a phone check gets no needs: iphone15."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import prompts, tool_rematch  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


why = prompts.confirm_refusal('CONFIRM: on the iPhone, open the run page and check the Needs you list scrolls')
check('phone CONFIRM refused', bool(why))
check('refusal names the simulator', 'simulator' in (why or '') and 'ui-sim.sh' in (why or ''))
check('refusal names Chromium at 390 px', '390' in (why or ''))
check('tried simulator passes', prompts.confirm_refusal(
    'CONFIRM: on the iPhone, Needs you scrolls; tried the simulator, it cannot show the real scroll') is None)
check('login passes', prompts.confirm_refusal('CONFIRM: on the iPhone, log in to the App Store') is None)
check('Windows CONFIRM refused', bool(prompts.confirm_refusal('CONFIRM: the installer runs on Windows')))
check('DECIDE untouched', prompts.confirm_refusal('DECIDE: on the iPhone, which layout? [A / B]') is None)

tools = {'iphone15': {'label': 'iPhone 15 Pro'}, 't490': {'label': 'ThinkPad T490'}}
new = {'iphone15': 'd1', 't490': 'd2'}
check('phone check: no needs: iphone15',
      tool_rematch.match('open the page on the iPhone 15 and tap Send', tools, new, set()) == '')
asks = [('CONFIRM', 'X1', '', 'on the iPhone, tap Send', '', '', False)]
check('phone CONFIRM not reopened with needs: iphone15', tool_rematch.confirm_picks(asks, tools, new, set(), {}) == [])
check('t490 check still matched', tool_rematch.match('fps on the t490', tools, new, set()) == 't490')

sys.exit(1 if fails else 0)
