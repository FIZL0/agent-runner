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


if __name__ == '__main__':
    sys.exit(report([test_still_broken_keeps_model, test_bad_model_blocks]))
