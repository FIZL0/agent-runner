"""B1141: a note or a still-broken link never ends up in a task's model: field, and a bad model: blocks."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, has, report  # noqa: E402

from agent_runner import model_check as M  # noqa: E402
from agent_runner import plan as P  # noqa: E402


def _plan(t):
    todo, done = Path(t) / 'TODO.md', Path(t) / 'DONE.md'
    todo.write_text('# TODO\n', encoding='utf-8')
    done.write_text('# Done\n- [x] **R25** Menu top bar keeps a fixed size | test: menu\n', encoding='utf-8')
    return todo, done


def test_still_broken_keeps_model():
    with tempfile.TemporaryDirectory() as t:
        todo, done = _plan(t)
        tid = P.add('B', 'menu top bar still keeps a fixed size | model: sonnet', todo=todo, done=done)
        line = todo.read_text(encoding='utf-8')
        has(line, 'still broken after R25', 'the repeat is linked')
        eq(M.own_model(tid, P.lines(todo)), 'sonnet', 'the link stays out of the model field')
        P.note(tid, 'the person adds this', todo=todo)
        eq(M.own_model(tid, P.lines(todo)), 'sonnet', 'a note stays out of the model field')


def test_bad_model_blocks():
    for ok in ('sonnet', 'haiku', 'opus', 'claude-sonnet-4-5', 'ollama:qwen3:32b', ''):
        eq(M.bad(ok), '', f'{ok!r} may be a model')
    has(M.bad('sonnet (still broken after R25) — a note'), 'no model name', 'words are no model')
    with tempfile.TemporaryDirectory() as t:
        todo = Path(t) / 'TODO.md'
        todo.write_text('# TODO\n- [ ] **B1** fix it | model: sonnet (oops) — note\n- [ ] **B2** ok | model: opus\n',
                        encoding='utf-8')
        check(M.stop_bad('B1', P.lines(todo), todo=todo), 'a bad model stops the start')
        check(not M.stop_bad('B2', P.lines(todo), todo=todo), 'a good one starts')
        text = todo.read_text(encoding='utf-8')
        has(text, r'- \[~\] \*\*B1\*\*', 'blocked under Needs you')
        has(text, 'no model name', 'with the reason')


def test_bad_model_runs_on_default():
    print('B1201: a model: field that is no model name starts on the default, never under Needs you')
    with tempfile.TemporaryDirectory() as t:
        todo = Path(t) / 'TODO.md'
        todo.write_text("# TODO\n- [ ] **B663** fix it | model: sonnet (still broken after R43: first say why R43's "
                        "check missed it)\n", encoding='utf-8')
        said = []
        eq(M.refuse(1, 'B663', todo, P.lines, said.append), False, 'the session starts')
        has(todo.read_text(encoding='utf-8'), r'- \[ \] \*\*B663\*\*', 'not blocked')
        has(' '.join(said), 'runs on the default model', 'the log says so')


class _C:
    models = {'code': 'opus'}

    def task_model(self, tid, own='', size=''):
        return 'opus'


def test_unavailable_retries():
    print('B1201: a session stopped on a model it cannot use goes on with the default model')
    from agent_runner import slots
    err = ("There's an issue with the selected model (sonnet). It may not exist or you may not have access to it. "
           "Run /model to pick a different model.")
    turns = {'s1': [{'type': 'user', 'message': {'content': 'go'}},
                    {'type': 'assistant', 'isApiErrorMessage': True, 'message': {'content': [{'text': err}]}}],
             's2': [{'type': 'assistant', 'message': {'content': [{'text': 'done'}]}}]}
    keep, slots.entries = slots.entries, lambda sid, skip_bad=False: iter(turns.get(sid, []))
    try:
        got = M.retry_due('B663', 's1', 'sonnet', _C())
        eq(got and got[0], 'opus', 'on the default model')
        has(got and got[1] or '', 'cannot be used', 'with why')
        eq(M.retry_due('B663', 's1', 'opus', _C()), None, 'the default itself failing: nothing else to try')
        eq(M.retry_due('B663', 's2', 'sonnet', _C()), None, 'a session that ended well: nothing')
    finally:
        slots.entries = keep


if __name__ == '__main__':
    sys.exit(report([test_still_broken_keeps_model, test_bad_model_blocks, test_bad_model_runs_on_default,
                     test_unavailable_retries]))
