#!/usr/bin/env python3
"""F675: `done --review` says how the spec review ended; done refuses a missing or malformed one."""
from __future__ import annotations

from types import SimpleNamespace as NS

from _check import check, eq, report

from agent_runner import brief, done_refusals as D


def main() -> None:
    eq(D.review_line('nothing'), 'review: nothing', 'nothing')
    eq(D.review_line('skipped'), 'review: skipped (small)', 'skipped')
    eq(D.review_line('fixed:the empty case'), 'review: fixed the empty case', 'fixed')
    eq(D.review_line('filed:B12,F13'), 'review: filed B12,F13', 'filed')
    eq(D.review_line('fixed:a label;filed:B12'), 'review: fixed a label; filed B12', 'fixed and filed')
    for bad in ('', 'none', 'fixed:', 'filed:', 'filed:not an id', 'review: nothing', 'skipped (small)', ';filed:B12'):
        eq(D.review_line(bad), None, f'malformed {bad!r}')
    a = NS(id='F1', review=None, blocked=None)
    why = D.review_refusal(a, needed=True) or ''
    check('--review nothing' in why and 'Nothing ticked' in why, 'missing: names the exact flag', why)
    eq(D.review_refusal(a, needed=False), None, 'not owed: no refusal')
    why = D.review_refusal(NS(id='F1', review='ok', blocked=None), needed=True) or ''
    check("'ok'" in why and 'fixed:<what>' in why, 'malformed: refused with the forms', why)
    eq(D.review_refusal(NS(id='F1', review='filed:B2', blocked=None), needed=True), None, 'good: taken')
    check(D.review_needed(NS(id='F1', blocked='CONFIRM: x')) is False, 'a blocked task owes none')
    check('--review nothing' in brief.REVIEW_PROMPT and 'review: nothing' not in brief.REVIEW_PROMPT,
          'the brief asks for the flag, not the old line')
    check('--review skipped' in brief.ONCE_REVIEW, 'the one-shot brief too')


if __name__ == '__main__':
    raise SystemExit(report([main]))
