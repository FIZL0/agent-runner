"""F830b: the Needs-you review swept over a whole project, the items already waiting included, and from Runner Home
over every project it lists: a needless item closes (its task reopens with the reason), a jargon one is reworded, each
change is in run.log with its reason, and nothing is reviewed twice."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from _check import check, eq, git, report, run

from agent_runner import home, plan as P
from agent_runner.config import Config
from agent_runner.need_review_sweep import filtered, items, sweep

TMP = Path(tempfile.mkdtemp(prefix='need-sweep-'))
TODO = """# TODO

### Next

- [ ] **F1** Make the thing
- [ ] **F2** Check the colours
- [ ] **F3** Pick a name
- [ ] **F4** Plain one
"""


def make_repo(name: str) -> Path:
    repo = TMP / name
    (repo / 'plan').mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan/TODO.md').write_text(TODO, encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    for tid, why in (('F2', 'CONFIRM: run the unit tests by hand'),
                     ('F3', 'DECIDE: Rename slot_cfg in loop.py? [Yes / No]'),
                     ('F4', 'DECIDE: Should the app be blue? [Yes (recommended) / No]')):
        r = run(repo, 'plan', 'block', tid, why)
        check(r.returncode == 0, f'{tid} blocked', r.stderr)
    return repo


def model(prompt: str) -> str:
    if 'unit tests' in prompt:
        return json.dumps({'action': 'close', 'reason': 'an agent can run the tests on this machine'})
    if 'slot_cfg' in prompt:
        return json.dumps({'action': 'rewrite', 'reason': 'code names', 'question': 'Rename the setting?',
                           'options': [{'name': 'Yes', 'rec': True}, {'name': 'No'}]})
    return json.dumps({'action': 'keep', 'reason': 'plain already'})


def waiting(repo: Path) -> dict[str, str]:
    return {a[1]: a[3] for a in P.asks(Config(repo).todo)}


def test_sweep_shrinks_and_logs():
    repo = make_repo('one')
    before = waiting(repo)
    eq(sorted(before), ['F2', 'F3', 'F4'], 'three items wait before the sweep')
    (Config(repo).notes('asks')).mkdir(parents=True, exist_ok=True)
    Config(repo).notes('asks', 'F3.json').write_text('{"summary": "slot_cfg", "where": "here", "options": [{"name": "Do slot_cfg"}]}', encoding='utf-8')
    calls = []
    lines = sweep(repo, lambda p: calls.append(p) or model(p))
    after = waiting(repo)
    eq(sorted(after), ['F3', 'F4'], 'the needless item is gone after one sweep')
    check('Rename the setting?' in after.get('F3', ''), 'the jargon item is reworded', after.get('F3'))
    check('slot_cfg' not in after.get('F3', ''), 'its code name is gone')
    kept = json.loads(Config(repo).notes('asks', 'F3.json').read_text(encoding='utf-8'))
    eq(kept.get('where'), 'here', 'the reworded item keeps its ask file')
    check('slot_cfg' not in json.dumps(kept), 'the ask file takes the new words and options', kept)
    check('reopened by the Needs-you review' in (repo / 'plan/TODO.md').read_text(), 'the closed task notes why')
    log = Config(repo).notes('run.log').read_text(encoding='utf-8')
    check('closed F2' in log and 'an agent can run the tests' in log, 'run.log names the close and its reason', log)
    check('reworded F3' in log, 'run.log names the rewording', log)
    eq(len(lines), 2, 'two changes reported')
    eq({v['action'] for v in filtered(repo)}, {'close', 'rewrite'}, 'filtered lists what the review changed')
    check(all(v.get('reason') for v in filtered(repo)), 'each filtered item has a reason')
    eq(git(repo, 'status', '--porcelain', '--', 'plan/TODO.md'), '', 'the plan edits are committed')
    n = len(calls)
    sweep(repo, lambda p: calls.append(p) or model(p))
    eq(len(calls), n, 'a second sweep reviews nothing again, the reworded item included')
    check(all(i['label'] in ('DECIDE', 'CONFIRM', 'BLOCKED') for i in items(repo)), 'only person asks are swept')


def test_home_sweeps_every_project():
    a, b = make_repo('a'), make_repo('b')
    said = []
    w = home.NeedSweep(roots=lambda: [a, TMP / 'missing', b], sweep=lambda r: sweep(Path(r), model), log=said.append)
    eq(w.look(), 2, 'both projects swept, the broken one skipped')
    eq(sorted(waiting(a)), ['F3', 'F4'], 'project a shrank')
    eq(sorted(waiting(b)), ['F3', 'F4'], 'project b shrank')
    check(any('closed F2' in s for s in said), 'Home logs what it filtered', said)




def _age(repo: Path, days: float = 2) -> None:
    """Move every second-look time back `days` days, as if the last look was that long ago."""
    f = Config(repo).notes('need-relook.json')
    data = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    for v in data.values():
        v['at'] -= days * 86400
    f.write_text(json.dumps(data), encoding='utf-8')


def _land(repo: Path, line: str) -> None:
    done = repo / 'plan/DONE.md'
    done.write_text(done.read_text(encoding='utf-8') + line + '\n', encoding='utf-8')


def relook_model(calls: list, verdict: dict):
    def ask(prompt: str) -> str:
        if 'there is news' in prompt:
            calls.append(prompt)
            return json.dumps(verdict if 'Task F4' in prompt else {'action': 'keep', 'reason': 'unsure'})
        return json.dumps({'action': 'keep', 'reason': 'plain already'})
    return ask


def test_second_look_on_landed_fix():
    """B1277a: a fix that lands after the ask reopens the task, with the reason noted, and does not tick it."""
    repo = make_repo('landed')
    calls = []
    ask = relook_model(calls, {'action': 'reopen', 'reason': 'F9 fixed the signing'})
    sweep(repo, ask, say=lambda s: None)
    eq(calls, [], 'no second look right after the first review')
    sweep(repo, ask, say=lambda s: None)
    eq(calls, [], 'no second look without news')
    _land(repo, '- [x] **F9** Re-sign the test app so the checks run again')
    sweep(repo, ask, say=lambda s: None)
    eq(calls, [], 'landed tasks bring no look before a day has passed')
    _age(repo)
    lines = sweep(repo, ask, say=lambda s: None)
    check(calls and 'F9' in calls[0], 'the landed task is in the second look', calls)
    check(any('reopened F4' in s for s in lines), 'the item is reopened', lines)
    eq(sorted(waiting(repo)), ['F2', 'F3'], 'F4 no longer waits on a person')
    todo = (repo / 'plan/TODO.md').read_text(encoding='utf-8')
    check('- [ ] **F4**' in todo and 'F9 fixed the signing' in todo, 'reopened, not ticked, with the reason', todo)
    n = len(calls)
    _age(repo)
    sweep(repo, ask, say=lambda s: None)
    eq(len(calls), n, 'no further look once nothing new landed')


def test_second_look_on_answering_note():
    """B1277a: a note added to the task brings a look at once; it answers the ask, so the task reopens."""
    repo = make_repo('noted')
    calls = []
    ask = relook_model(calls, {'action': 'reopen', 'reason': 'a note says it is signed in'})
    sweep(repo, ask, say=lambda s: None)
    r = run(repo, 'plan', 'note', 'F4', 'the person: blue is fine, go')
    check(r.returncode == 0, 'note added', r.stderr)
    sweep(repo, ask, say=lambda s: None)
    eq(len(calls), 1, 'the new note brings one second look')
    check('blue is fine' in calls[0], 'the note is in the second look', calls)
    eq(sorted(waiting(repo)), ['F2', 'F3'], 'the answered item is reopened')


def test_second_look_unsure_changes_nothing():
    repo = make_repo('unsure')
    calls = []
    ask = relook_model(calls, {'action': 'keep', 'reason': 'not sure'})
    sweep(repo, ask, say=lambda s: None)
    run(repo, 'plan', 'note', 'F4', 'still thinking about colours')
    before = (repo / 'plan/TODO.md').read_text(encoding='utf-8')
    lines = sweep(repo, ask, say=lambda s: None)
    eq(len(calls), 1, 'the note brought a look')
    eq(lines, [], 'unsure: nothing reported')
    eq((repo / 'plan/TODO.md').read_text(encoding='utf-8'), before, 'unsure: the plan is unchanged')
    sweep(repo, ask, say=lambda s: None)
    eq(len(calls), 1, 'the same note brings no second look again')


if __name__ == '__main__':
    raise SystemExit(report([test_sweep_shrinks_and_logs, test_home_sweeps_every_project, test_second_look_on_landed_fix,
                             test_second_look_on_answering_note, test_second_look_unsure_changes_nothing]))
