"""B1093: a control session is told where its option-tasks files go (the run's notes, wherever runner.toml puts
them), and to keep a concept's page on the run page rather than publish it to claude.ai unasked."""
from __future__ import annotations

import tempfile
from pathlib import Path
from unittest import mock

from _check import check, git, report
from agent_runner import state as RS
from agent_runner import control as K
from agent_runner import guide as G


def _repo() -> Path:
    d = Path(tempfile.mkdtemp(prefix='agent-runner-optplace-'))
    git(d, 'init', '-q')
    (d / 'README.md').write_text('demo\n')
    git(d, 'add', '-A')
    git(d, 'commit', '-qm', 'start')
    RS.init(d)
    return d


def test_option_tasks_in_configured_notes():
    print('B1093: the brief names the option-tasks folder in the configured notes (opentennis: context/notes)')
    _repo()
    with mock.patch.dict(RS.C.run, {'notes': 'context/notes'}):
        brief = K.control_brief()
    check('context/notes/option-tasks/' in brief, 'the configured notes folder is named')
    check('.runner/option-tasks/' not in brief, 'not the default .runner one')
    check('another project' in brief, 'a question about another project still goes there')
    with mock.patch.dict(RS.C.run, {'notes': '/abs/notes'}):
        check('/abs/notes/option-tasks/' in K.control_brief(), 'an absolute notes folder as it is')


def test_concept_page_stays_on_run_page():
    print('B1093: a concept page is kept on the run page (plan concept --file); claude.ai only when asked')
    page = G.TOPICS['concepts']
    check('--file' in page and 'run page' in page, 'files the page as a run page copy')
    check('only when the person asks' in page.lower(), 'the Artifact tool only when asked')


def test_concept_file_alone():
    print('B1093: `plan concept "T" --file page.html`, no --page: filed with its copy kept on the run page')
    import re
    import subprocess
    import sys
    d = _repo()
    (d / 'plan').mkdir()
    (d / 'plan' / 'TODO.md').write_text('# TODO\n\n', encoding='utf-8')
    page = d / 'opts.html'
    page.write_text('<p>options</p>', encoding='utf-8')
    run = Path(__file__).resolve().parent.parent / 'run'
    r = subprocess.run([sys.executable, str(run), 'plan', 'concept', 'a look', '--file', str(page)], cwd=str(d),
                       capture_output=True, text=True, timeout=60)
    m = re.search(r'concept (K\d+) filed', r.stdout)
    check(bool(m), 'filed', r.stdout + r.stderr)
    if m:
        check(f'/concept/{m[1]}' in r.stdout, 'its run page address printed', r.stdout)
        check('options' in RS.C.notes('concepts', f'{m[1]}.html').read_text(encoding='utf-8'), 'its copy kept')


if __name__ == '__main__':
    raise SystemExit(report([test_option_tasks_in_configured_notes, test_concept_page_stays_on_run_page,
                             test_concept_file_alone]))
