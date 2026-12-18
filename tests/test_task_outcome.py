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


F = outcome.from_flags


def test_flags():
    """F674: the outcome reads only done's flags."""
    eq(F()['result'], 'fixed', 'no --result reads as fixed')
    o = F(skipped=['Chromium screenshot'], by=['runner'], leftover='phone keeps the build')
    eq((o['result'], o['checks']), ('check skipped', ['Chromium screenshot']), 'a runner check is named')
    eq(o['leftover'], 'phone keeps the build', '--leftover read')
    check(outcome.needs_person(o), 'a skipped runner check asks the person')
    eq(F('not-possible')['result'], 'not possible', '--result not-possible')
    o = F('partial', filed='K1, K2', next='try X', did='did Y')
    eq((o['filed'], o['next'], o['did']), (['K1', 'K2'], 'try X', 'did Y'), '--filed, --next, --did')
    o = F(skipped=['tap it', 'look'], by=['device', 'person'])
    eq((o['result'], o['checks'], o['by_hand']), ('fixed', [], ['tap it', 'look']), 'by-hand checks: no card')
    check(not outcome.needs_person(F('fixed')), 'fixed asks nothing')
    eq(F(reproduced='no')['reproduced'], 'no', '--reproduced read')
    eq(F(result=None, skipped=[], by=[])['checks'], [], 'commit-message lines are not read at all')


def test_refusals():
    R = outcome.refusal
    eq(R('F1', 'fixed'), None, 'fixed is fine')
    eq(R('F1', 'partial', filed='K3'), None, 'partial with --filed')
    eq(R('F1', 'partial', next='try X'), None, 'partial with --next')
    has(R('F1', 'partial'), '--filed', 'a partial with neither is refused, naming the fix')
    has(R('F1', 'not possible'), '--result not-possible', 'a bad value names the right one')
    has(R('F1', 'check skipped'), '--skipped-check', 'check skipped points to --skipped-check')
    has(R('F1', 'done'), r'fixed\|partial\|not-possible', 'an unknown value lists the values')
    has(R('F1', skipped=['x'], by=[]), 'its own --by', 'a check without --by')
    has(R('F1', skipped=['x'], by=['robot']), r'person\|device\|runner', 'a bad --by')
    has(R('F1', skipped=[' '], by=['device']), 'names the check', 'an empty check')
    has(R('B1', reproduced='maybe'), r'yes\|no', 'a bad --reproduced')
    has(R('F1', reproduced='no'), r'bug \(B\) task', '--reproduced only on a B task')
    eq(R('B1', reproduced='no'), None, '--reproduced no on a B task')
    has(R('B1'), 'is a bug task', 'F776: a B task without --reproduced is refused')
    eq(R('B1', reproduced='obvious'), None, 'F776: --reproduced obvious on a plain code fix')
    eq(outcome.refusal('B1', blocked=True), None, 'F776: a blocked B task needs no --reproduced')
    check(outcome.still_broken('still broken, the menu does nothing') and outcome.still_broken('Still broken')
          and not outcome.still_broken('Close, it is fine'), 'F776: a still-broken reply is read')
    has(' '.join(outcome.still_argv('B1', {'files': ['a.py']}, 'still broken on the phone')),
        "why B1's check missed", 'F776: the reopened task asks why the old check missed')
    has(R('F1', 'partial', filed='K9', known={'K1'}), 'no such task in the plan', 'a --filed id not in the plan')
    eq(R('F1', 'partial', filed='K1', known={'K1'}), None, 'a --filed id in the plan')
    from agent_runner import brief
    for flag in ('--result fixed|partial|not-possible', '--skipped-check', 'person|device|runner', '--leftover',
                 '--filed', '--next', '--did'):
        check(flag in brief.PROMPT, f'the brief names {flag}')
    from argparse import Namespace
    from agent_runner import done_refusals
    has(done_refusals.outcome_refusal(Namespace(id='F1', result='partial', skipped_check=[], by=[], filed=None,
                                                next=None, reproduced=None)), 'Nothing ticked', 'done refuses it')


def test_items():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        from agent_runner import option_tasks as ot
        old = ot._dir
        ot._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            eq(outcome.on_done(c, 'B9', 'B9 done', F('fixed')), '', 'a fixed task says nothing')
            said = outcome.on_done(c, 'B523', 'B523 no way found, keep Choose',
                                   F('not-possible', next='try the share sheet instead'))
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
            has(q[0][1], 'share sheet', "the queue-able option carries --next")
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
            outcome.on_done(c, 'B523', 'B523 no way', F('not-possible'))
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
            outcome.on_done(c, 'B523', 'B523 subject unused', F('partial', next='try the share sheet',
                                                                  did='added a test, missing row not reproduced'))
            k = outcome.card(c, 'B523')
            eq(k['summary'], 'Left to do: try the share sheet', 'F720: the headline says what is left')
            eq(k['said'], 'added a test, missing row not reproduced', 'the commit subject when no write-up is kept')
            eq(k['options'], ['Fix it', 'Close, it is fine', 'Queue: try the share sheet', 'Drop the bug'], 'F673: the buttons')
            eq(outcome.buttons('F9', {}), ['Fix it', 'Close, it is fine'], 'F712: fix it first, then close')
            eq(outcome.answer_of('Queue: try the share sheet'), outcome.ANSWERS[1], 'the named idea queues')
            eq(outcome.answer_of('Close, it is fine'), outcome.ANSWERS[0], 'close')
            c.notes('writeups', 'B523.md').write_text('added a test that passes on current code\n', encoding='utf-8')
            eq(outcome.said(c, 'B523'), 'added a test that passes on current code', "finish's line wins")
            from agent_runner import need_detail, state
            was, state.C = state.C, c
            try:
                d = need_detail.detail('OUTCOME', 'outcome-B523', 'Ended partial', 'Choose button', '')
            finally:
                state.C = was
            eq((d['said'], d['title'], d['steps']), ('Choose', 'Choose button', []), 'the card: titled by the task')
            has(d['summary'], 'passes on current code', "F673: the card's line is what the agent did")
            eq(d['lead'], ['Left to do: try the share sheet'], 'then what is open')
            added = []
            r = json.loads(c.notes('outcome', 'B523.json').read_text())
            old_add = ot._plan_add
            ot._plan_add = lambda a: added.append(a) or 'B1'
            try:
                got = ot.queue(r['question'], outcome.ANSWERS[1], add=ot._plan_add)
            finally:
                ot._plan_add = old_add
            has(got[0][1], 'share sheet', 'the next idea queues')
            has(outcome.close('outcome-B523', c, 'Queue: try the share sheet'), 'closed', 'and the item closes')
            eq(outcome.card(c, 'B523'), {}, 'no card once closed')
        finally:
            ot._dir = old


def test_fix_it():
    """F712: 'Fix it' is the first button, recommended; it queues a fix task after the source task and closes."""
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        from agent_runner import option_tasks as ot
        old = ot._dir
        ot._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        added = []
        outcome._plan_add = lambda a: added.append(a) or 'B77'
        try:
            outcome.on_done(c, 'B523', 'B523 x', F('partial', did='the fix did not hold'))
            eq(outcome.card(c, 'B523')['options'][0], 'Fix it', 'Fix it is first')
            eq(outcome.detail(c, 'B523').rsplit('[', 1)[1], 'Fix it / Close, it is fine / Drop the bug]', 'first in the bracket, no recommended text')
            outcome._plan_add = lambda a: ''
            has(outcome.close('outcome-B523', c, 'Fix it'), 'could not be queued', 'a refused add keeps the card')
            outcome._plan_add = lambda a: added.append(a) or 'B77'
            from agent_runner import ui_model_actions as A
            old_label = A.U.need_label
            A.U.need_label = lambda tid: 'OUTCOME'
            try:
                eq(A.answer_argv('outcome-B523', 'Fix it', button=True)[0], ['plan', 'confirm', 'outcome-B523', 'Fix it'],
                   'the tap settles it with plan confirm')
            finally:
                A.U.need_label = old_label
            has(outcome.close('outcome-B523', c, 'Fix it'), 'B77 is queued', 'tapping it queues a task')
            eq(added[0][0], 'B', 'a bug task')
            has(added[0][1], 'B523', 'naming the source task')
            has(added[0][1], 'the fix did not hold', 'carrying what was seen')
            eq(added[0][2:4], ['--after', 'B523'], 'after the source task')
            eq(outcome.card(c, 'B523'), {}, 'and the card closes')
        finally:
            outcome._plan_add = None
            ot._dir = old


def test_release():
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        c.done.write_text(c.done.read_text() + '- [x] **V7** Release 1.2.0\n- [x] **V8** Release 1.3.0\n', encoding='utf-8')
        o = F(skipped=['release workflow and gh release view'], by=['runner'])
        eq(outcome.on_done(c, 'V7', 'V7 release', o), '', 'a release task files no card for the post-merge check')
        eq(outcome.card(c, 'V7'), {}, 'no outcome card for V7')
        outcome.on_done(c, 'V8', 'V8 release', F('fixed'))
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


def test_release_from_start():
    """B86 (archer): a V task that publishes its release during its session (archer's V7 ran ios_build.sh, release
    at 21:22Z, done at 21:29Z) is measured from the task's start, not its done/merge."""
    import datetime as dt
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        c.done.write_text(c.done.read_text() + '- [x] **V7** Release 1.2.0\n', encoding='utf-8')
        start = dt.datetime.now().replace(microsecond=0) - dt.timedelta(minutes=14)
        evs = [{'time': (start - dt.timedelta(hours=2)).isoformat(), 'kind': 'started', 'id': 'V7'},
               {'time': (start - dt.timedelta(hours=2)).isoformat(), 'kind': 'part landed', 'id': 'V7'},
               {'time': start.isoformat(), 'kind': 'started', 'id': 'V7'},
               {'time': (start + dt.timedelta(minutes=5)).isoformat(), 'kind': 'started', 'id': 'V7',
                'text': 'slot 1: V7 resumed with the person\'s answer'},
               {'time': start.isoformat(), 'kind': 'started', 'id': 'V8'}]
        c.notes('events.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in evs), encoding='utf-8')
        outcome.on_done(c, 'V7', 'V7 release', F('fixed'))
        published = start.timestamp() + 7 * 60  # during the session, 7 minutes before done
        seen = []
        got = outcome.check_releases(c, released=lambda since: seen.append(since) or (
            ('ok', '') if published >= since - 300 else ('pending', '')), add=lambda a: 'B99')
        eq(got, [], 'a release made during the V task counts')
        eq(seen, [start.timestamp()], 'measured from the try\'s first start, not a resume or an older try')
        check(not list(c.notes('outcome-release', 'x').parent.glob('*.json')), 'pending check cleared')
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        before = __import__('time').time()
        outcome.pend_release(c, 'V9')
        at = json.loads(c.notes('outcome-release', 'V9.json').read_text())['at']
        check(at >= before - 1, 'no start event: falls back to done\'s time')


def test_follow_up():
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        c.todo.write_text('# TODO\n- [ ] **K33** (follow-up) the rest of F598\n', encoding='utf-8')
        c.done.write_text(c.done.read_text() + '- [x] **F598** Thing\n- [x] **F586** Other\n', encoding='utf-8')
        said = outcome.on_done(c, 'F598', 'F598 scoped', F('partial', next='more'))
        has(said, 'K33', 'a partial with a follow-up in the plan says so')
        eq(outcome.card(c, 'F598'), {}, 'and raises no Needs you item')
        check(c.notes('outcome-history', 'F598.json').exists(), 'it is kept in the history')
        outcome.on_done(c, 'F586', 'F586 scoped', F('partial', next='the other half'))
        check(outcome.card(c, 'F586'), 'a partial with only --next still asks')
        c.todo.write_text(c.todo.read_text() + '- [ ] **T40** something\n', encoding='utf-8')
        has(outcome.on_done(c, 'F586', 'F586', F('partial', filed='T40')), 'filed as T40', '--filed goes to history')
        has(outcome.on_done(c, 'B9', 'B9', F(skipped=['tap it on the iPhone'], by=['device'])), 'outcome-by-hand',
            'a device check goes on the by-hand list')
        eq(outcome.card(c, 'B9'), {}, 'no card of its own for a by-hand check')
        outcome.on_done(c, 'B523', 'B523', F(skipped=['read the wording aloud'], by=['person']))
        rows = [r for r in outcome.asks(c) if r[1] == 'outcome-by-hand']
        eq(len(rows), 1, 'one Try these by hand item for both tasks')
        eq((rows[0][3], rows[0][5]), ('2 checks to try by hand: 1 on iPhone, 1 anywhere', 'Try these by hand'), 'its text')
        k = outcome.card(c, 'by-hand')
        eq(k['checks'], ['iPhone:', 'Fixed thing: tap it on the iPhone', 'Anywhere:',
                         'Choose button on the phone: read the wording aloud'],
           'the card lists every check, in plain words (F735: no ids)')
        has(outcome.detail(c, 'by-hand'), 'read the wording aloud', 'and its detail')
        outcome.close('outcome-by-hand', c)
        eq([r for r in outcome.asks(c) if r[1] == 'outcome-by-hand'], [], 'closing clears the list')
        has(outcome.on_done(c, 'B523', 'B523', F(skipped=['visual regression run'], by=['runner'])),
            'lists under Needs you', 'a runner check still asks')


def test_by_hand_button():
    """B1055: the by-hand list's 'Tried them all' button settles it with plan confirm, not nothing."""
    from agent_runner import ui_model_actions as A
    old = A.U.need_label
    A.U.need_label = lambda tid: 'OUTCOME'
    try:
        eq(A.answer_argv('outcome-by-hand', outcome.HAND_ANSWER, button=True)[0],
           ['plan', 'confirm', 'outcome-by-hand', outcome.HAND_ANSWER], 'Tried them all closes the list')
        eq(A.answer_argv('outcome-B523', 'whatever', button=True)[0], [], 'an unknown answer still does nothing')
    finally:
        A.U.need_label = old


if __name__ == '__main__':
    sys.exit(report([test_flags, test_refusals, test_items, test_keep_without_state, test_card, test_fix_it, test_release,
                     test_release_from_start, test_follow_up, test_by_hand_button]))
