#!/usr/bin/env python3
"""F554: PR mode's `[git] pr_queue`: an approved, green pull request goes in GitHub's merge queue (`gh pr merge
--auto`) once per head; one waiting for review, red or in conflict does not, and with the setting off nothing does.

    python3 tests/test_pr_queue.py        (no network, no git)
"""
from __future__ import annotations

import subprocess
import sys
from types import SimpleNamespace
from unittest import mock

from _check import check, eq, report

from agent_runner import pr_queue as Q, state as S  # noqa: E402

REC = {'key': 'F1', 'number': 7, 'branch': 'task/F1'}
OK = {'state': 'OPEN', 'reviewDecision': 'APPROVED', 'mergeable': 'MERGEABLE', 'headRefOid': 'abc',
      'statusCheckRollup': [{'name': 'test', 'conclusion': 'SUCCESS'}]}


class Gh:
    def __init__(self, code=0):
        self.calls, self.code = [], code

    def __call__(self, *a):
        self.calls.append(a)
        return subprocess.CompletedProcess(a, self.code, '', 'no merge queue' if self.code else '')


def test_due():
    print('which pull requests are due')
    check(Q.due(REC, OK), 'approved and green')
    check(Q.due(REC, {**OK, 'reviewDecision': None}), 'no review asked by the repo')
    check(not Q.due(REC, {**OK, 'reviewDecision': 'REVIEW_REQUIRED'}), 'waiting for review')
    check(not Q.due(REC, {**OK, 'mergeable': 'CONFLICTING'}), 'in conflict')
    check(not Q.due(REC, {**OK, 'statusCheckRollup': [{'name': 't', 'conclusion': 'FAILURE'}]}), 'red CI')
    check(not Q.due(REC, {**OK, 'state': 'MERGED'}), 'merged')
    check(not Q.due({**REC, 'queued': 'abc'}, OK), 'already queued at this head')
    check(Q.due({**REC, 'queued': 'old'}, OK), 'a new head after a fix is queued again')


def test_enqueue():
    print('gh pr merge --auto, only with the setting on')
    logs = []
    with mock.patch.object(S, 'log', lambda m, *a: logs.append(m)):
        for on, want in ((False, None), (True, 'abc')):
            S.C, gh = SimpleNamespace(pr=True, pr_queue=on), Gh()
            eq(Q.enqueue(REC, OK, 'o/r', gh), want, f'queued with pr_queue={on}')
            eq(gh.calls, [('pr', 'merge', '7', '--repo', 'o/r', '--auto')] if on else [], 'the call')
        eq(Q.enqueue(REC, OK, 'o/r', Gh(1)), None, 'a refusal queues nothing')
    check(any('could not go in the merge queue: no merge queue' in m for m in logs), 'the refusal is said', logs)


if __name__ == '__main__':
    sys.exit(report([test_due, test_enqueue]))
