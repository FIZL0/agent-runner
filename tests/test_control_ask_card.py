"""B1345: a chat's card of a question it stored in another project (`plan ask --project`) reads that project's store:
its option counts, its tap (the tasks go to that project's plan) and its answer.

    python3 tests/test_control_ask_card.py
"""
from __future__ import annotations

import os
from pathlib import Path

from _check import check, eq, report  # noqa: F401 (sets the suite's own environment first)
from _ui_model import fake_run, in_tmp

from agent_runner import chat_question as Q, option_tasks as O, plan as P, state as S, ui_model_chat as UC

QUESTION = 'Should the other project drop its old built-in lab page? [Drop it (recommended) / Leave it]'


def rows(path: str) -> list:
    return [{'type': 'user', 'uuid': 'u0', 'message': {'role': 'user', 'content': 'ask agent-runner'}},
            {'type': 'assistant', 'uuid': 'a1', 'message': {'role': 'assistant', 'content': [
                {'type': 'tool_use', 'id': 't1', 'name': 'Bash',
                 'input': {'command': 'agent-runner plan ask "…" --project ~/repos/other'}}]}},
            {'type': 'user', 'uuid': 'u1', 'message': {'role': 'user', 'content': [
                {'type': 'tool_result', 'tool_use_id': 't1',
                 'content': f'stored 1 option task for 1 option: {path}\nasked as x'}]}},
            {'type': 'assistant', 'uuid': 'a2', 'message': {'role': 'assistant', 'content': [
                {'type': 'text', 'text': 'I asked it in the other project.'}]}}]


@in_tmp
def test_card_reads_the_store_it_asked_into(tmp: Path) -> None:
    there = fake_run(tmp / 'there')
    rc = O.ask_command([QUESTION, '--project', str(there), '--option', 'Drop it',
                        'C', 'Drop the old built-in lab page and its route', '--files', 'agent_runner/lab.py'])
    eq(rc, 0, 'plan ask --project stores it')
    stored = next(O._dir().glob('*.json'))
    here = fake_run(tmp / 'here')  # the asking chat's own project
    check(O._dir() != stored.parent, 'the asking chat has a store of its own')
    a = Q.ask(rows(str(stored)), bare=True)
    check(a and a['question'].startswith('Should the other project'), 'the asking chat has its card', a)
    live = UC.with_task_counts({'ask': a})
    eq(live['ask'].get('tasks'), {'Drop it': 1}, "the card counts the tasks stored in the project it asked")
    eq(Q.tapped(a['question']), False, 'not answered yet')
    res = UC.option_queue('c1', a['question'], 'Drop it')
    check(res.get('ok'), 'a tap on the card queues the stored task', res)
    S.init(there)
    check('built-in lab page' in S.C.todo.read_text(), 'the task went to the plan of the project asked', S.C.todo.read_text()[-400:])
    S.init(here)
    check('built-in lab page' not in S.C.todo.read_text(), 'not to the asking chat\'s own plan')
    eq(Q.tapped(a['question']), True, 'the card is answered once its option was queued there')


if __name__ == '__main__':
    raise SystemExit(report([test_card_reads_the_store_it_asked_into]))
