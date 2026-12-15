"""B1095: the run page's lab relay hands the lab its own token, also when Runner Home swapped it for the run's."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent_runner import web_lab  # noqa: E402

bad = 0


def check(got, want, what):
    global bad
    if got != want:
        bad += 1
        print(f'FAIL {what}: {got!r} != {want!r}')
    else:
        print(f'ok   {what}')


check(web_lab.target('/lab/x/', 't=lab'), '/?t=lab', 'the page\'s own t=lab')
check(web_lab.target('/lab/x/', 't=RUNTOKEN'), '/?t=lab', 'Home\'s run token is replaced')
check(web_lab.target('/lab/x/', 't=RUNTOKEN&a=1'), '/?t=lab&a=1', 'other words stay')
check(web_lab.target('/lab/x/lab/print', ''), '/lab/print', 'no query, none added')
check(web_lab.target('/lab/x/events', 'since=3'), '/events?since=3', 'no t, none added')
# F804a: the lab's example snapshot gets made-up changes to review, and presses on them answer as a run would
import json
import subprocess
import tempfile

PAGE = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'


def logic_js(cases):
    """Run 063-lab-settings.logic.js and 064-lab-review.logic.js in node on `cases` ([function name, *args] each)."""
    js = ''.join((PAGE / n).read_text(encoding='utf-8') for n in ('063-lab-settings.logic.js', '064-lab-review.logic.js'))
    js += ("\nconst cases=JSON.parse(require('fs').readFileSync(0,'utf8'));"
           "process.stdout.write(JSON.stringify(cases.map(([fn,...a])=>eval(fn)(...a))));\n")
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'lab.js').write_text(js, encoding='utf-8')
        r = subprocess.run(['node', str(Path(d) / 'lab.js')], input=json.dumps(cases), capture_output=True, text=True,
                           timeout=60)
    check(r.returncode, 0, 'node runs the lab script ' + r.stderr[-400:])
    return json.loads(r.stdout or 'null') or [None] * len(cases)

lab = {'machine': 'lab', 'example': True, 'review': [], 'needs_digest': {'line': 'Nothing waits.'}}
got = logic_js([['labReviewShown', lab, {}], ['labReviewShown', lab, {'F91': 'approve', 'F93': 'drop', 'B92': 'reopen'}],
                ['labReviewShown', {'machine': 'm', 'review': []}, {}],
                ['labReviewDone', {}, 'review_approve', {'pid': 'pitch2', 'keys': ['B94@1ab0003']}],
                ['labReviewDone', {'B94': 'approve'}, 'review_approve', {'pid': 'pitch2', 'keys': ['B94@1ab0003']}],
                ['labReviewDone', {}, 'act_other', {}], ['labReviewParse', '{"F91":"approve","zz":"x"}']])
full, part, real, ok, gone, other, parsed = got
check(len(full['review']), 2, 'two example pitches')
check(full['needs_review']['count'], 4, 'four changes wait')
check(all(c['diff'].startswith('diff --git') for r in full['review'] for c in r['changes']), True, 'each change has its code')
check([r['id'] for r in part['review']], ['pitch2'], 'a pitch with every change answered is gone')
check(real.get('needs_review'), None, 'a real snapshot stays as it is')
check(ok, {'kept': {'B94': 'approve'}, 'answer': {'ok': True, 'out': ''}}, 'Approve keeps the answer')
check(gone['answer']['ok'], False, 'an answered change waits no more')
check(other, None, 'other actions are not the lab review\'s')
check(parsed, {'F91': 'approve'}, 'only known changes are kept')
sys.exit(1 if bad else 0)
