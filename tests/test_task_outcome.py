"""F570: a task's outcome on done: anything but fixed, a skipped check or leftover state asks the person."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, has, report  # noqa: E402

from agent_runner import option_tasks, outcome  # noqa: E402


class Conf:
    def __init__(self, d: Path):
        self.d = d
        self.todo, self.done = d / 'TODO.md', d / 'DONE.md'
        self.todo.write_text('# TODO\n', encoding='utf-8')
        self.done.write_text('# Done\n- [x] **B523** Choose button on the phone | files: app.py\n'
                             '- [x] **B9** Fixed thing\n', encoding='utf-8')
        self.journal = d / 'journal'
        (self.journal / '2026-01-01-b523-choose').mkdir(parents=True)
        (self.journal / '2026-01-01-b523-choose' / 'notes.md').write_text(
            '# B523\nTried the picker; no way found.\n\n**Next:** try the share sheet instead\n', encoding='utf-8')

    def notes(self, *parts):
        p = self.d / 'notes' / Path(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


def test_parse():
    eq(outcome.parse('B1 x\n\nreview: nothing')['result'], 'fixed', 'no result line reads as fixed')
    o = outcome.parse('B1 x\nresult: check skipped: Chromium screenshot\nleftover: phone keeps the build')
    eq(o['checks'], ['Chromium screenshot'], 'a skipped check is named')
    eq(o['leftover'], 'phone keeps the build', 'leftover read')
    check(outcome.needs_person(o), 'a skipped check asks the person')
    eq(outcome.parse('x', result='not possible')['result'], 'not possible', '--result wins')
    check(not outcome.needs_person(outcome.parse('result: fixed')), 'fixed asks nothing')


def test_items():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        from agent_runner import option_tasks as ot
        old = ot._dir
        ot._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            eq(outcome.on_done(c, 'B9', 'B9 done\nresult: fixed'), '', 'a fixed task says nothing')
            said = outcome.on_done(c, 'B523', 'B523 no way found, keep Choose\nresult: not possible')
            has(said, 'outcome-B523', 'done names the item')
            rows = outcome.asks(c)
            eq([r[1] for r in rows], ['outcome-B523'], 'only the not-possible task is under Needs you')
            eq(rows[0][0], 'OUTCOME', 'its label')
            d = outcome.detail(c, 'B523')
            has(d, 'no way found', 'the journal excerpt')
            has(d, 'Asked: Choose button', 'what the task asked')
            r = json.loads(c.notes('outcome', 'B523.json').read_text())
            opts = option_tasks.stored(r['question'])
            eq(sorted(opts), sorted(outcome.ANSWERS), 'the three options are stored')
            q = opts["Queue the journal's next idea"]
            has(q[0][1], 'share sheet', "the queue-able option carries the journal's next idea")
            has(q[0][1], 'files: app.py', 'and the task\'s files')
            outcome.close('outcome-B523', c)
            eq(outcome.asks(c), [], 'accept as is closes it')
        finally:
            ot._dir = old


def test_keep_without_state():
    """B920: `done` runs with state.C unset; storing the options must not crash."""
    from agent_runner import state
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        old, state.C = state.C, None
        try:
            outcome.on_done(c, 'B523', 'B523 no way\nresult: not possible')
            r = json.loads(c.notes('outcome', 'B523.json').read_text())
            root = c.notes('option-tasks', 'x').parent
            eq(len(option_tasks.stored(r['question'], root=root)), 3, 'options stored under c notes')
            outcome.close('outcome-B523', c)
            eq(option_tasks.stored(r['question'], root=root), {}, 'close drops them')
        finally:
            state.C = old


def test_card():
    """B941: an ended-partial outcome's card shows the agent's line and the three answers, and an answer settles it."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        from agent_runner import option_tasks as ot
        old = ot._dir
        ot._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            outcome.on_done(c, 'B523', 'B523 added a test, missing row not reproduced\nresult: partial')
            k = outcome.card(c, 'B523')
            eq(k['summary'], 'Ended partial', 'the headline')
            eq(k['said'], 'added a test, missing row not reproduced', 'the commit subject when no write-up is kept')
            eq(k['options'], list(outcome.ANSWERS), 'the answers')
            c.notes('writeups', 'B523.md').write_text('added a test that passes on current code\n', encoding='utf-8')
            eq(outcome.said(c, 'B523'), 'added a test that passes on current code', "finish's line wins")
            from agent_runner import need_detail, state
            was, state.C = state.C, c
            try:
                d = need_detail.detail('OUTCOME', 'outcome-B523', 'Ended partial', 'Choose button', '')
            finally:
                state.C = was
            eq((d['said'], d['summary'], d['steps']), ('Choose', 'Ended partial', []), 'the card: a choice, no bare step')
            has(' '.join(d['lead']), 'passes on current code', "the card shows the agent's line")
            added = []
            r = json.loads(c.notes('outcome', 'B523.json').read_text())
            old_add = ot._plan_add
            ot._plan_add = lambda a: added.append(a) or 'B1'
            try:
                got = ot.queue(r['question'], outcome.ANSWERS[1], add=ot._plan_add)
            finally:
                ot._plan_add = old_add
            has(got[0][1], 'share sheet', 'the next idea queues')
            has(outcome.close('outcome-B523', c, outcome.ANSWERS[1]), 'closed', 'and the item closes')
            eq(outcome.card(c, 'B523'), {}, 'no card once closed')
        finally:
            ot._dir = old


def test_release():
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        c.done.write_text(c.done.read_text() + '- [x] **V7** Release 1.2.0\n- [x] **V8** Release 1.3.0\n', encoding='utf-8')
        msg = 'V7 release\nresult: check skipped: release workflow and gh release view'
        eq(outcome.on_done(c, 'V7', msg), '', 'a release task files no card for the post-merge check')
        eq(outcome.card(c, 'V7'), {}, 'no outcome card for V7')
        outcome.on_done(c, 'V8', 'V8 release\nresult: fixed')
        added = []
        res = {'V7': ('ok', ''), 'V8': ('failed', 'Release failed:\nError: tag exists')}
        orig = outcome.gh_release
        state = iter(['V7', 'V8'])
        got = outcome.check_releases(c, released=lambda since: res[next(state)],
                                     add=lambda a: added.append(a) or 'B99')
        eq(got, ['B99'], 'only the failed release queues a fix task')
        eq(len(added), 1, 'one task queued')
        has(added[0][1], 'Error: tag exists', 'the fix task names the failure')
        has(added[0][1], 'V8', 'and the release task')
        check(not list(c.notes('outcome-release', 'x').parent.glob('*.json')), 'both pending checks cleared')
        check(outcome.gh_release is orig, 'gh untouched')
        outcome.pend_release(c, 'V7')
        eq(outcome.check_releases(c, now=1e12 - 10, released=lambda s: ('pending', '')), [], 'pending waits')
        eq(outcome.check_releases(c, now=1e12 + outcome.RELEASE_WAIT, released=lambda s: ('pending', ''),
                                  add=lambda a: 'B100'), ['B100'], 'no release after the wait queues a fix task')


def test_follow_up():
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        c.todo.write_text('# TODO\n- [ ] **K33** (follow-up) the rest of F598\n', encoding='utf-8')
        c.done.write_text(c.done.read_text() + '- [x] **F598** Thing\n- [x] **F586** Other\n', encoding='utf-8')
        said = outcome.on_done(c, 'F598', 'F598 scoped\nresult: partial')
        has(said, 'K33', 'a partial with a filed follow-up says so')
        eq(outcome.card(c, 'F598'), {}, 'and raises no Needs you item')
        check(c.notes('outcome-history', 'F598.json').exists(), 'it is kept in the history')
        outcome.on_done(c, 'F586', 'F586 scoped\nresult: partial')
        check(outcome.card(c, 'F586'), 'a partial with nothing filed still asks')
        has(outcome.on_done(c, 'B9', 'B9\nresult: check skipped: tap it on the iPhone by hand'), 'not under Needs you',
            'a skipped by-hand check goes to the history')
        eq(outcome.card(c, 'B9'), {}, 'no card for a by-hand check')
        has(outcome.on_done(c, 'B523', 'B523\nresult: partial\nmissing: the second screen'), 'not under Needs you',
            'a partial that notes what is missing goes to the history')
        has(outcome.on_done(c, 'B523', 'B523\nresult: check skipped: visual regression run'), 'lists under Needs you',
            'an automated skip still asks')


if __name__ == '__main__':
    sys.exit(report([test_parse, test_items, test_keep_without_state, test_card, test_release, test_follow_up]))
