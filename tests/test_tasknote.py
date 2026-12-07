"""F552: a task's text drops its plan-line prefix; tags and files come apart (agent_runner/page/099-tasknote.logic.js; 010-plan.logic.js's exports are overwritten by 090's).

    python3 tests/test_tasknote.py        (needs node)
"""
from __future__ import annotations

import shutil

from _check import eq, report, check

from agent_runner import web as W
from _web import logic_js


def test_parts():
    if not shutil.which('node'):
        print('  (node missing: skipped)')
        return
    line = '- [ ] **C76** (follow-up, low) Move `x` onto idb. Check: node --test a | files: a.js, b.js | held: yes'
    r = logic_js([['taskTextParts', line], ['taskTextParts', '# Result\nNo drop.\n- a\n- b']])
    eq(r[0], {'body': 'Move `x` onto idb. Check: node --test a', 'tags': ['follow-up', 'low', 'held: yes'],
              'files': ['a.js', 'b.js']}, 'prefix gone, tags and files apart')
    b = '- [~] **B9** (bug) Fix the card. | files: a.js, b.js BLOCKED: (after F1) waits on F1'
    eq(logic_js([['taskTextParts', b]])[0], {'body': 'Fix the card.', 'tags': ['bug', 'blocked: (after F1) waits on F1'],
                                             'files': ['a.js', 'b.js']}, 'a [~] line: clean body, BLOCKED a tag')
    eq(r[1]['tags'], [], 'a journal has no tags')
    check(r[1]['body'].startswith('# Result\n\nNo drop.'), 'a heading is a block of its own', r[1]['body'])


def test_page_uses_it():
    page = W.PAGE.read_text(encoding='utf-8')
    check('<pre class="tasktext" data-k="text:' not in page, 'no raw task text box left')
    check('.tasknote{' in page, 'the note style is on the page')


if __name__ == '__main__':
    raise SystemExit(report([test_parts, test_page_uses_it]))
