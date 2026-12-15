"""B1059: a control session's question about a filed concept (its id, or its concept page link) rides on the
concept and files no follow-up; an open follow-up about a concept already answered is settled.

    python3 tests/test_control_ask.py
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from _check import FAILED, check

from agent_runner import option_tasks as O, plan as P

LINK = 'https://x.test/p/agent-runner/concept/chat1814aef45?t=tok'
Q = ("How should agent-runner's Needs you view work, instead of the wide-screen list and detail? (K48) "
     "[A: tap a card to expand it, as before / B: expand, and concept pages show inside the card (recommended) / "
     f"C: B with two columns of cards on wide screens] {LINK}")


def plan(follow: bool) -> tuple[Path, Path]:
    d = Path(tempfile.mkdtemp())
    todo, done = d / 'TODO.md', d / 'DONE.md'
    f = (f'- [~] **F703** (follow-up, normal) Control session 184 asked the person: "{Q}" Carry on from their answer'
         f' — BLOCKED: DECIDE: {Q}\n') if follow else ''
    todo.write_text('# TODO\n\n### Next\n\n' + f)
    done.write_text('# DONE\n\n'
                    f'- [x] **K48** Needs you: back to tap-to-expand cards — concept page: {LINK}\n'
                    "- [x] **F702** Build the option a person approves on concept K48's page: Needs you: back to "
                    f'tap-to-expand cards — approved ({LINK}): B\n')
    return todo, done


print('a closed session whose last question names an answered concept files nothing')
todo, done = plan(False)
root = Path(tempfile.mkdtemp())
keep, went = O.concept_asks('c184', [('a', Q)], todo, done, lambda t, x: None, root)
check(keep == [] and went == ['K48'], f'rides on the concept by its id: {keep} {went}')
bare = Q.replace(' (K48)', '')
keep, went = O.concept_asks('c185', [('a', bare)], todo, done, lambda t, x: None, root)
check(keep == [] and went == ['K48'], f'and by its concept page link alone: {keep} {went}')
own = 'Which colour for K48 cards? [Red / Blue]'
keep, _ = O.concept_asks('c186', [('a', own)], todo, done, lambda t, x: None, root)
check(keep == [('a', own)], 'a question of its own about the concept is still filed (B1030)')

print('answering the concept settles an open follow-up that asks it')
todo, done = plan(True)
check(O.concept_followups(todo, done) == [('F703', 'K48')], 'the follow-up is found')
check(O.settle_followups(todo, done) == ['F703'], 'settled')
check(all('**F703**' not in l for l in P.lines(todo)), 'and closed')
check(any('**F703**' in l and 'concept K48' in l for l in P.lines(done)), 'archived, noted')
check(O.concept_followups(todo, done) == [], 'nothing left to settle')

print("F805: a Needs you card about a concept links its page and previews it")
import json, re, subprocess  # noqa: E401,E402
home = (Path(__file__).resolve().parent.parent / 'agent_runner/page/050-home.js').read_text(encoding='utf-8')
fn = re.search(r'^function chatNeedConceptId\(c\)\{.*\}$', home, re.M)
check(bool(fn), 'chatNeedConceptId is there')
check('Open concept' in home and 'data-cnprev' in home and '<iframe class="cnprev"' in home, 'link and preview')
if fn:
    cases = [{'question': 'Queue the build of the option? (K53)', 'options': [{'name': 'A'}]},
             {'question': Q, 'options': []}, {'question': 'Which colour? [Red / Blue]', 'options': []}]
    js = fn.group(0) + f'\nprocess.stdout.write(JSON.stringify({json.dumps(cases)}.map(chatNeedConceptId)))'
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and json.loads(r.stdout) == ['K53', 'chat1814aef45', ''], f'concept ids: {r.stdout} {r.stderr[-300:]}')

raise SystemExit(1 if FAILED else 0)
