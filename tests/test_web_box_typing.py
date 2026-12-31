"""B1221: the chat message box keeps phone keyboard help (autocorrect, capitals, spelling, suggestions)."""
import re, sys, pathlib
src = ''.join(((pathlib.Path(__file__).resolve().parent.parent / 'agent_runner/page') / f).read_text(encoding='utf-8') for f in ('070-plan.js', '070-plan_need.js', '070-plan_task.js'))
m = re.search(r'<textarea rows="1" data-in[^>]*>', src)
bad = []
if not m: bad.append('no composer textarea')
else:
    for a in ('autocorrect="on"', 'autocapitalize="sentences"', 'spellcheck="true"', 'autocomplete="on"'):
        if a not in m.group(0): bad.append('missing ' + a)
for b in bad: print('FAIL', b)
print('ok' if not bad else 'failed')
sys.exit(1 if bad else 0)
