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
sys.exit(1 if bad else 0)
