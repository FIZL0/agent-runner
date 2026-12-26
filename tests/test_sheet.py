#!/usr/bin/env python3
"""F18: pick sheets for a DECIDE with options.

    python3 tests/test_sheet.py        (no network; a few seconds, mostly git)

A DECIDE with `<notes>/sheets/<ID>.json` shows one line under Needs you and in the feed ('<summary>. Pick on the
sheet or reply go') with the sheet's link; `sheet ID --html` renders the page (questions with answers, the
recommended one preselected, a Why, a sticky bar with Send); the reply Send gives, or 'go', reopens the task
with each answer in its note; `[run] questionnaires = false` turns it off.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report, run
from agent_runner import brief as BRIEF, control as CONTROL, plat as PLAT, state as RS, status as STATUS  # noqa: E402

from agent_runner import plan_drop
from agent_runner import plan as P  # noqa: E402
from agent_runner import sheet as S  # noqa: E402

URL = 'https://claude.ai/code/artifact/0000-pick'
SPEC = {
    'title': 'F2 config cleanup', 'summary': '2 config cleanups ready, 1 optional',
    'intro': 'F2 audited the config keys.',
    'groups': [
        {'heading': 'Remove keys', 'questions': [
            {'id': 'backend', 'q': 'How should the runner know which backend to use?',
             'answers': ['Work it out from `agent`', 'Keep `run.backend`'], 'recommended': 0, 'keep': 1,
             'why': 'Only two projects set it, both to the default.'}]},
        {'heading': 'Rename', 'questions': [
            {'id': 'silent', 'q': 'Rename `silent`?', 'answers': ['Keep it', 'notify', 'rc_quiet'],
             'recommended': 0, 'keep': 0, 'why': 'The name does not say what goes quiet.'}]},
    ]}


def make(tmp: Path, toml: str = '') -> tuple[Path, dict]:
    root = tmp / 'proj'
    root.mkdir()
    git(root, 'init', '-q')
    (root / 'runner.toml').write_text('[run]\nremote = false\n' + toml, encoding='utf-8')
    (root / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(root, 'add', '-A')
    git(root, 'commit', '-qm', 'start')
    env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
    env.pop('AGENT_RUNNER', None)
    for text in ('signing setup | files: a.py', 'config cleanup | files: b.py'):
        check(run(root, 'plan', 'add', 'F', text, env=env).returncode == 0, f'added {text}')
    return root, env


def test_spec():
    print('a sheet is questions with answers: checked, parsed, spelled out')
    eq(S.problems(SPEC), [], 'the example is a sheet')
    bad = json.loads(json.dumps(SPEC))
    bad['groups'][0]['questions'][0]['answers'] = ['only one']
    del bad['summary']
    has('; '.join(S.problems(bad)), r'no "summary".*backend: "answers" must list 2 or 3', 'says what is wrong')
    bad['groups'][0]['questions'][0]['answers'] = list('abcd')
    has('; '.join(S.problems(bad)), r'backend: "answers" must list 2 or 3', 'four answers are too many')
    try:
        S.parse_picks(SPEC, 'yes')
        check(False, "'yes' is not taken as go (it may answer another item)")
    except ValueError:
        check(True, "'yes' is not taken as go (it may answer another item)")
    eq(S.parse_picks(SPEC, 'go'), {'backend': 0, 'silent': 0}, "'go' is the recommended set")
    eq(S.parse_picks(SPEC, 'Recommended'), {'backend': 0, 'silent': 0}, "and so is 'recommended'")
    eq(S.parse_picks(SPEC, 'F2 picks: backend=b silent=c'), {'backend': 1, 'silent': 2}, "Send's reply line")
    eq(S.parse_picks(SPEC, 'silent=b'), {'backend': 0, 'silent': 1}, 'one it does not name keeps its recommended')
    for wrong in ('F2 picks: nope=a', 'backend=c', 'F2 picks: 1b 2a'):
        try:
            S.parse_picks(SPEC, wrong)
            check(False, f'{wrong!r} is refused')
        except ValueError:
            check(True, f'{wrong!r} is refused')
    eq(S.changes(SPEC, S.parse_picks(SPEC, 'go')), 1, 'the recommended set changes one thing')
    note = S.picks_note(SPEC, {'backend': 1, 'silent': 2})
    has(note, r'^picks on the sheet: backend \(How should the runner know which backend to use\?\): Keep run\.backend; '
              r'silent \(Rename silent\?\): rc_quiet$', 'each question with its answer spelled out')
    has(S.picks_note(SPEC, {}), r'Work it out from agent \(recommended\)', 'recommended ones say so')


def test_page():
    print('the page: grouped questions, answer buttons, recommended preselected, Why, sticky bar, no numbers')
    page = S.render(SPEC, 'F2')
    has(page, r'^<title>F2 config cleanup</title>', 'its title first')
    for want in ('Remove keys', 'Rename', 'How should the runner know which backend to use?', 'recommended',
                 '<summary>Why</summary>', 'changes picked', '>Recommended</button>', '>Send</button>',
                 'position:fixed', 'prefers-color-scheme: dark', 'max(16px,env(safe-area-inset-left'):
        check(want in page, f'has {want!r}')
    has(page, r'<code>agent<\\/code>', '`backticks` show as code')
    check('<html' not in page and '<body' not in page, 'no skeleton of its own (the Artifact tool adds it)')
    evil = json.loads(json.dumps(SPEC))
    evil['groups'][0]['questions'][0]['q'] = '</script><script>alert(1)</script>'
    check('<script>alert(1)' not in S.render(evil, 'F2'), 'question text is escaped')
    check(not re.search(r'>\s*\d+\s*[.)-]\s', page), 'no option numbers on the page')


def test_db():
    print('F54: Send writes {id, picks} to the page\'s artifact db; the control session reads it back')
    eq(S.CAPABILITIES, {'db': {}}, 'the page declares the db capability')
    check('wake' not in S.CAPABILITIES['db'], 'R8: no db wake list (the artifact service drops it; it wakes nothing)')
    page = S.render(SPEC, 'F2')
    has(page, re.escape("window.claude.use('db')"), 'Send opens the page\'s db')
    has(page, re.escape("db.doc('picks/'+S.tid).set({id:S.tid,picks:txt,"), 'and writes {id, picks} to picks/<ID>')
    has(page, r'navigator\.clipboard\.writeText', 'and copies the line where there is no db')
    has(page, r'Say "sent" in the chat with the run', 'and tells the person how the run hears of it')
    from agent_runner import guide as G
    has(G.topic('needs'), r'ArtifactData tool \(`get`, the\s+sheet\'s url, collection `picks`',
        'the needs guide (C2: the control brief points at it) reads the db')
    has(G.CONTROL, r'`\{cmd\} guide needs`', 'and the control brief points at it')
    has(BRIEF.SHEET_PROMPT, r'\{runner\} sheet \{tid\} --publish', 'F411: the slot brief says to let the runner publish it')
    check('Artifact' not in BRIEF.SHEET_PROMPT, 'and names no Artifact tool')


def test_needs_you():
    print('a DECIDE with a sheet: one line and its link in status and the feed')
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t))
        RS.init(root)
        todo = RS.C.todo
        P.block('F2', f'DECIDE: 2 config cleanups ready, 1 optional {URL}', todo=todo)
        text = STATUS.status_text(False, {}, [], {}, 0.0, waiting=STATUS.waiting_ok())
        has(text, r'reply with your answer \[F2\]', 'no sheet yet: the plain DECIDE line')
        f = RS.C.notes('sheets', 'F2.json')
        f.write_text(json.dumps(SPEC), encoding='utf-8')
        check(BRIEF.has_sheet('F2'), 'has_sheet finds <notes>/sheets/F2.json')
        text = STATUS.status_text(False, {}, [], {}, 0.0, waiting=STATUS.waiting_ok())
        lines = text.splitlines()
        i = next((n for n, l in enumerate(lines) if '[F2]' in l), -1)
        check(i >= 0 and lines[i].endswith('2 config cleanups ready, 1 optional. Pick on the sheet or reply go [F2]'),
              'status: one line, the summary and what to do', text)
        eq(lines[i + 1:i + 2], [f'    {URL}'], 'and the sheet\'s link under it')
        line = '=== 2026-11-20T14:35:00 F2: merged, blocked'
        nl = STATUS.needs_you_line(line, {}, dt.datetime(2026, 11, 20, 15, 0), STATUS.waiting_ok())
        eq(nl, f'14:35  {RS.ROOT.name} needs you: 2 config cleanups ready, 1 optional. Pick on the sheet or reply go [F2]  {URL}',
           'the feed line links the sheet')
        check('runner-waiting' not in CONTROL.control_ask('F2: go') and URL not in CONTROL.control_ask('F2: go'),
              'B790: a control session\'s first message carries neither the line nor the link')

        p = BRIEF.prompt_for('F2', 1, 1, root, 'main')
        has(p, r'When you block with `DECIDE:` on a choice', 'the slot brief says when to write a sheet')
        has(p, re.escape(str(f)), 'and where')
        has(p, re.escape(f'{RS.C.command} sheet F2 --publish'), 'and how to publish it')
        has(p, r'no option numbers anywhere', 'questions with answers, not a numbered list')

        RS.C.run['questionnaires'] = False
        try:
            check('sheet' not in BRIEF.prompt_for('F2', 1, 1, root, 'main'), 'questionnaires = false: not in the brief')
            text = STATUS.status_text(False, {}, [], {}, 0.0, waiting=STATUS.waiting_ok())
            has(text, r'reply with your answer \[F2\]', 'and status words it as a plain DECIDE')
        finally:
            RS.C.run['questionnaires'] = True


def test_answer():
    print('the picks sent from the sheet (or go) reopen the task with each answer in its note')
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t))
        todo = root / 'plan' / 'TODO.md'
        r = run(root, 'done', 'F2', 'F2: audit', '--no-test', '--blocked',
                f'DECIDE: 2 config cleanups ready, 1 optional {URL}', env=env)
        check(r.returncode == 0, 'blocked with DECIDE:', r.stdout + r.stderr)
        f = Path(run(root, 'sheet', 'F2', '--path', env=env).stdout.strip())
        eq(f, root / '.runner' / 'sheets' / 'F2.json', '--path: where it goes')
        r = run(root, 'sheet', 'F2', '--go', env=env)
        check(r.returncode == 1 and 'F2.json' in r.stderr, 'no sheet: says so', r.stderr)
        f.write_text(json.dumps(SPEC), encoding='utf-8')
        out = Path(t) / 'sheet.html'
        r = run(root, 'sheet', 'F2', '--html', str(out), env=env)
        check(r.returncode == 0 and out.is_file() and 'How should the runner' in out.read_text(encoding='utf-8'),
              '--html writes the page', r.stdout + r.stderr)
        has(r.stdout, r'sheet F2 --publish', 'and says how to publish it')
        r = run(root, 'sheet', 'F2', '--picks', 'F2 picks: backend=z', env=env)
        check(r.returncode == 2 and 'backend=z' in r.stderr, 'a pick the sheet has not is refused', r.stderr)
        has(todo.read_text(encoding='utf-8'), r'^- \[~\] \*\*F2\*\*', 'and the task still waits')
        r = run(root, 'sheet', 'F2', '--picks', 'F2 picks: backend=b silent=a', env=env)
        check(r.returncode == 0, 'the picks go through', r.stdout + r.stderr)
        has(todo.read_text(encoding='utf-8'),
            r'^- \[ \] \*\*F2\*\* .*your answer \(DECIDE .*\): picks on the sheet: backend \(.*\): Keep run\.backend; '
            r'silent \(.*\): Keep it \(recommended\)$', 'reopened, the picks spelled out in its note')


def test_go():
    print("'go' answers with the recommended set")
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t))
        todo = root / 'plan' / 'TODO.md'
        run(root, 'done', 'F2', 'F2: audit', '--no-test', '--blocked', f'DECIDE: cleanups ready {URL}', env=env)
        f = root / '.runner' / 'sheets' / 'F2.json'
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(SPEC), encoding='utf-8')
        r = run(root, 'sheet', 'F2', '--go', '--note=- after  Friday', env=env)
        check(r.returncode == 0, 'go goes through', r.stdout + r.stderr)
        has(todo.read_text(encoding='utf-8'), r'^- \[ \] \*\*F2\*\* .*Work it out from agent \(recommended\).*; note: - after Friday$',
            'with the recommended answers and the words beside them noted (F162a)')


def test_pick_links_f138():
    print('F138: Send gives a link that answers the run (no page token); /pick on a sheet runs sheet --picks')
    link = 'https://box.tail.ts.net:8771/pick?id=F2&k=CODE'
    page = S.render(SPEC, 'F2', pick=link)
    check(json.dumps(link) in page and "S.pick+'&o='+encodeURIComponent(txt)" in page,
          'the page carries the link; Send adds its picks line to it')
    check('"pick": ""' in S.render(SPEC, 'F2'), 'no link: Send keeps today\'s flow')
    check('"pick": ""' in S.render(SPEC, 'F2', pick='http://box:8770/?t=TOKEN'), 'only an https link is kept')
    from unittest import mock
    from agent_runner import state as ST, ui_model as U, ui_model_actions as UA, web as W
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t))
        run(root, 'done', 'F2', 'F2: audit', '--no-test', '--blocked', f'DECIDE: cleanups ready {URL}', env=env)
        f = root / '.runner' / 'sheets' / 'F2.json'
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(SPEC), encoding='utf-8')
        ST.init(root)
        ran = []
        with mock.patch.object(UA, 'RUN', [lambda argv: (ran.append(argv), (0, 'ok'))[1]]):
            code = W.pick_code('F2')
            got = W.pick('F2', 'F2 picks: backend=b silent=a', code)
            eq(got[0], 200, 'a good code answers the sheet')
            eq(W.pick('F2', 'go', code)[0], 409, 'and is burnt')
            W.pick('F2', 'go', W.pick_code('F2'))
        eq(ran, [['sheet', 'F2', '--picks', 'F2 picks: backend=b silent=a'], ['sheet', 'F2', '--go']],
           "the picks line is sheet --picks; 'go' is sheet --go")


def test_clear_b204():
    print('B204: the sheet goes once its item is answered, dropped or blocks again; one written for its own block stays')
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t))
        RS.init(root)
        todo = RS.C.todo
        f = root / '.runner' / 'sheets' / 'F2.json'
        other = f.with_name('F1.json')

        def put(g: Path = f) -> None:
            g.parent.mkdir(parents=True, exist_ok=True)
            g.write_text(json.dumps(SPEC), encoding='utf-8')

        def gone(what: str) -> None:
            eq(sorted(p.name for p in f.parent.glob('F2.*')), [], f'{what}: gone')
            check(other.is_file(), f'{what}: another task\'s stays')

        def done(why: str) -> None:
            r = run(root, 'done', 'F2', 'F2: x', '--no-test', '--blocked', why, env=env)
            check(r.returncode == 0, f'done --blocked {why}', r.stdout + r.stderr)

        put(other)
        for what, argv in (('go', ('sheet', 'F2', '--go')), ('picks', ('sheet', 'F2', '--picks', 'F2 picks: silent=b')),
                           ('confirm', ('plan', 'confirm', 'F2', 'all of it')), ('change', ('plan', 'change', 'F2', 'no'))):
            put()
            done(f'DECIDE: {what} {URL}')
            check(f.is_file(), f'{what}: written just before its block, kept')
            r = run(root, *argv, env=env)
            check(r.returncode == 0, f'{what}: answered', r.stdout + r.stderr)
            gone(what)
        done('DECIDE: a later ask [Ask it (recommended) / Drop it]')
        r = run(root, 'sheet', 'F2', '--go', env=env)
        check(r.returncode == 1, 'a later ask with no sheet: go has none to run', r.stdout + r.stderr)
        run(root, 'plan', 'unblock', 'F2', env=env)

        ask = root / '.runner' / 'asks' / 'F2.json'
        for new, old in ((f, ask), (ask, f)):
            put(f), put(ask)
            done('DECIDE: one [Keep (recommended) / Drop]')
            new.unlink()
            done('DECIDE: two, only the old one left [Keep (recommended) / Drop]')
            check(not old.exists(), f'{old.parent.name}: the last block\'s own file, not written since: gone')
            put(f), put(ask)
            done('DECIDE: three [Keep (recommended) / Drop]')
            check(f.is_file() and ask.is_file(), 'both written since: kept')
            at = new.stat().st_mtime_ns + 10**9
            os.utime(new, ns=(at, at))
            done('DECIDE: four [Keep (recommended) / Drop]')
            eq((new.is_file(), old.is_file()), (True, False), f'{new.parent.name} written since stays, the old other one goes')
            P.unblock('F2', todo=todo)
            gone('unblock')

        put()
        P.block('F2', f'DECIDE: pick {URL}', todo=todo, keep_ask=True)
        here = os.getcwd()
        os.chdir(root)  # both state's config and the folder's are this plan's
        try:
            at = f.stat().st_mtime_ns + 10**9
            os.utime(f, ns=(at, at))
            P.block('F2', f'DECIDE: pick again {URL}', todo=todo, keep_ask=True)
        finally:
            os.chdir(here)
        check(f.is_file(), 'blocked again in the run\'s own process: a sheet written since stays')
        P.block('F2', 'fix first', todo=todo, after=['F1'])
        check(f.is_file(), 'waiting on a task first: the same ask comes back, with its sheet')
        P.block('F2', 'DECIDE: failed its merge', todo=todo, after=[])
        gone('the run blocks it')
        put()
        plan_drop.drop('F2', 'no', todo=todo)
        gone('drop')


ONE_SHOT = """#!/usr/bin/env python3
import json, os, sys
with open(os.environ['FAKE_ONESHOT_LOG'], 'a', encoding='utf-8') as f:
    f.write(json.dumps(sys.argv[1:]) + chr(10))
if os.environ.get('FAKE_FAIL'):
    sys.exit(1)
print('https://claude.ai/code/artifact/f2-sheet')
"""


def test_publish_f411():
    print('F411: sheet ID --publish: the runner publishes the sheet with its db, and prints and keeps the URL')
    if PLAT.WINDOWS:
        print('  (skipped on Windows: the fake one-shot is a POSIX script)')
        return
    with tempfile.TemporaryDirectory() as t:
        agent = Path(t) / 'claude'
        agent.write_text(ONE_SHOT, encoding='utf-8')
        agent.chmod(0o755)
        root, env = make(Path(t), f'agent = "{agent}"\n')
        log = Path(t) / 'log.jsonl'
        env |= {'FAKE_ONESHOT_LOG': str(log)}
        f = root / '.runner' / 'sheets' / 'F2.json'
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(SPEC), encoding='utf-8')
        r = run(root, 'sheet', 'F2', '--publish', env={**env, 'FAKE_FAIL': '1'})
        check(r.returncode == 1 and 'could not publish' in r.stderr, 'a one-shot that fails is a failure', r.stdout + r.stderr)
        copy = root / '.runner' / 'concepts' / 'F2_sheet.html'
        check(not copy.exists(), 'with no local copy standing in')
        r = run(root, 'sheet', 'F2', '--publish', env=env)
        check(r.returncode == 0, 'published', r.stdout + r.stderr)
        has(r.stdout, r'published: https://claude\.ai/code/artifact/f2-sheet', 'the URL is printed')
        argv = json.loads(log.read_text(encoding='utf-8').splitlines()[-1])
        page = f.with_suffix('.html')
        check(str(page) in argv[1] and json.dumps(S.CAPABILITIES) in argv[1] and 'as a new artifact' in argv[1],
              'the one-shot is asked to publish the page with the db capability', argv[1])
        check('>Send</button>' in page.read_text(encoding='utf-8'), 'the page it is handed is the sheet')
        run(root, 'sheet', 'F2', '--publish', env=env)
        argv = json.loads(log.read_text(encoding='utf-8').splitlines()[-1])
        check('f2-sheet' in argv[1] and json.dumps(S.CAPABILITIES) in argv[1], 'a second publish updates the same page', argv[1])
        run(root, 'done', 'F2', 'F2: audit', '--no-test', '--blocked', f'DECIDE: cleanups ready {URL}', env=env)
        check(f.with_suffix('.url').exists(), 'kept while it waits')
        run(root, 'sheet', 'F2', '--go', env=env)
        check(not f.with_suffix('.url').exists() and not page.exists(),
              'answered: its URL goes, so a later ask gets a page with none of the old picks')

        # no agent program here: the run page's copy (the other task: one answered on a sheet gets no buttons)
        toml = root / 'runner.toml'
        toml.write_text(toml.read_text(encoding='utf-8').replace(str(agent), str(agent) + '-gone'), encoding='utf-8')
        f = f.with_name('F1.json')
        copy = copy.with_name('F1_sheet.html')
        f.write_text(json.dumps(SPEC), encoding='utf-8')
        r = run(root, 'sheet', 'F1', '--publish', env=env)
        check(r.returncode == 0 and '/concept/F1_sheet' in r.stdout, 'no claude.ai: the run page shows it', r.stdout + r.stderr)
        check('[hidden]{display:none!important}' in copy.read_text(encoding='utf-8') and 'name="viewport"' in copy.read_text(encoding='utf-8'),
              'the copy has the head claude.ai would add')
        check('target="_blank"' not in copy.read_text(encoding='utf-8'), "its link opens in place (the copy's sandbox opens no tab)")
        run(root, 'done', 'F1', 'F1: audit', '--no-test', '--blocked', 'DECIDE: cleanups ready /concept/F1_sheet', env=env)
        RS.init(root)
        from agent_runner import ui_model as U
        row = next(n for n in U.needs_rows(STATUS.waiting_ok(), dt.datetime.now())[0] if n['id'] == 'F1')
        eq((row.get('page'), row.get('copy')), ('concept/F1_sheet', str(copy)), 'its Needs you item opens that copy')
        check(U.SHEET_GO_LABEL in [o['name'] for o in row.get('options') or []], 'and has the recommended picks button', row)
        run(root, 'sheet', 'F1', '--go', env=env)
        check(not copy.exists(), 'answered: the copy goes')


if __name__ == '__main__':
    raise SystemExit(report([test_spec, test_page, test_db, test_needs_you, test_answer, test_go, test_clear_b204, test_publish_f411, test_pick_links_f138]))
