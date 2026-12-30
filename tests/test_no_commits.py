#!/usr/bin/env python3
"""B1223: a model-API refusal in one session (a 400, e.g. an oversized screenshot) fails only that task: the run is
not paused, other tasks keep starting, and the task goes under Needs you once it keeps happening.

    python3 tests/test_no_commits.py        (no network; a few seconds of git)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from unittest import mock

from _check import check, eq, has, report

import test_no_commits_loop as T
from agent_runner import no_commits as N, plan as P
from agent_runner import state

IMG = ('API Error: 400 {"type":"error","error":{"type":"invalid_request_error","message":"messages.12.content.3.image.'
       'source.base64.data: At least one of the image dimensions exceed max allowed size: 8000 pixels",'
       '"code":"image_dimensions_too_large"}}')


def test_image_refusal(repo: Path) -> None:
    print('B1223: a 400 image_dimensions_too_large: the run goes on, only the task counts it')
    state.PAUSED[0] = False
    ev = repo / '.runner/events.jsonl'
    before = ev.read_text(encoding='utf-8').count(f'"kind": "{state.EV_HELD}"') if ev.exists() else 0
    with mock.patch.object(state, 'NOTIFY', False):
        T.empty_run(repo, IMG)
        check(not state.PAUSED[0], 'the run is not paused after one')
        check(T.starts('R2'), 'another task still starts')
        check(N.image_too_large(IMG), 'spotted as an oversized image')
        T.empty_run(repo, IMG)
    check(not state.PAUSED[0], 'the run is not paused after two')
    after = ev.read_text(encoding='utf-8').count(f'"kind": "{state.EV_HELD}"') if ev.exists() else 0
    eq(after - before, 0, 'no STOPPED alarm for the run')
    check(T.starts('R2'), 'other slots keep working')
    check(T.blocked('R1'), 'the refused task goes under Needs you when it keeps happening')
    a = [x for x in P.asks(repo / T.TODO) if x[1] == 'R1']
    has(str(a), 'image', 'its ask names the oversized image')
    T.fresh(repo)


def test_refusal_not_resumed() -> None:
    print('B1215: a session ended on that 400 is not a cut-off: it is never resumed, the task starts fresh')
    import json
    from agent_runner import watch as W
    ask = {'type': 'user', 'message': {'role': 'user', 'content': 'do R1'}}

    def err(text: str, kind: str | None) -> dict:
        d = {'type': 'assistant', 'isApiErrorMessage': True,
             'message': {'stop_reason': 'stop_sequence', 'content': [{'type': 'text', 'text': text}]}}
        if kind:
            d['error'] = kind
        return d
    rows = {'img': [ask, err(IMG, 'unknown')], 'bare': [ask, err(IMG, None)],
            'net': [ask, err("API Error: Can't reach the API server (EAI_AGAIN)", 'server_error')],
            'lim': [ask, err('API Error: 429 rate_limit_error', 'rate_limit')]}
    with mock.patch.object(W, 'entries', lambda sid, skip_bad=False: iter(json.loads(json.dumps(rows[sid])))):
        eq(W.cut_off('img'), None, 'an oversized image (error kind unknown) is no cut-off')
        eq(W.cut_off('bare'), None, 'nor with no error kind')
        check(bool(W.cut_off('net')), 'a network drop still resumes')
        check(bool(W.cut_off('lim')), 'a usage limit still resumes')


SAFE = ('API Error: Claude Code is unable to respond to this request, which appears to violate our Usage Policy. '
        'Our safeguards flagged this message.')


def test_safeguards_refusal(repo: Path) -> None:
    print('B1313: "safeguards flagged this message" (no HTTP code) is an API refusal, never a cut-off to resume')
    import json
    from agent_runner import watch as W
    check(N.api_error(SAFE), 'api_error spots the safeguards wording')
    check(not N.api_error('I think our safeguards are fine'), 'the agent\'s own words are not')
    rows = [{'type': 'user', 'message': {'role': 'user', 'content': 'do R1'}},
            {'type': 'assistant', 'isApiErrorMessage': True,
             'message': {'stop_reason': 'stop_sequence', 'content': [{'type': 'text', 'text': SAFE}]}}]
    with mock.patch.object(W, 'entries', lambda sid, skip_bad=False: iter(json.loads(json.dumps(rows)))):
        eq(W.cut_off('x'), None, 'not resumed: the session ends')
    state.PAUSED[0] = False
    with mock.patch.object(state, 'NOTIFY', False):
        T.empty_run(repo, SAFE)
        check(not state.PAUSED[0], 'the run is not paused')
        T.empty_run(repo, SAFE)
    check(T.blocked('R1'), 'the task goes under Needs you when it keeps happening')
    a = [x for x in P.asks(repo / T.TODO) if x[1] == 'R1']
    has(str(a), 'safeguards', 'its ask carries the API\'s words')
    T.fresh(repo)


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        repo = T.make_repo(Path(td).resolve())
        state.init(repo)
        return report([lambda: test_image_refusal(repo), test_refusal_not_resumed,
                       lambda: test_safeguards_refusal(repo)])


if __name__ == '__main__':
    sys.exit(main())
