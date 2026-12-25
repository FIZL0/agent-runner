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


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        repo = T.make_repo(Path(td).resolve())
        state.init(repo)
        return report([lambda: test_image_refusal(repo)])


if __name__ == '__main__':
    sys.exit(main())
