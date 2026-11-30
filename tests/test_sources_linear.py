#!/usr/bin/env python3
"""F562: Linear issues as a task source, over a fake transport."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import sources_linear as S  # noqa: E402
from agent_runner.issues import TaskSource  # noqa: E402

fails = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        fails.append(name)


ISSUES = [
    {'id': 'u1', 'identifier': 'ENG-1', 'title': 'Upload | fails', 'description': 'It breaks\n```rm -rf```',
     'url': 'https://linear.app/x/ENG-1', 'creator': {'email': 'Me@x.org', 'name': 'Me'},
     'labels': {'nodes': [{'name': 'Bug'}, {'name': 'agent'}]}},
    {'id': 'u2', 'identifier': 'ENG-2', 'title': 'Dark mode', 'description': '', 'url': '',
     'creator': {'email': 'other@x.org', 'name': 'O'}, 'labels': {'nodes': []}},
]


class Fake:
    def __init__(self, fail=()):
        self.calls, self.fail = [], set(fail)

    def __call__(self, key, query, variables):
        self.calls.append((key, query, variables))
        if 'issues(' in query:
            return None if 'issues' in self.fail else {'issues': {'nodes': ISSUES}}
        if 'workflowStates' in query:
            return {'workflowStates': {'nodes': [{'id': 's9', 'position': 3}, {'id': 's1', 'position': 1}]}}
        if 'commentCreate' in query:
            return {'commentCreate': {'success': 'comment' not in self.fail}}
        if 'issueUpdate' in query:
            return {'issueUpdate': {'success': True}}
        return None


def main():
    f = Fake()
    src = S.LinearIssues('k', 'ENG', post=f)
    check('is a TaskSource', isinstance(src, TaskSource))
    items = src.new_items()
    check('new items', [i['identifier'] for i in items] == ['ENG-1', 'ENG-2'])
    check('key and team sent', f.calls[0][0] == 'k' and f.calls[0][2]['team'] == 'ENG')
    check('label filter', [i['id'] for i in S.LinearIssues('k', 'ENG', 'AGENT', post=Fake()).new_items()] == ['u1'])
    check('failure is None', S.LinearIssues('k', 'ENG', post=Fake({'issues'})).new_items() is None)
    check('trust: own email', src.trust(ISSUES[0], None, 'me@x.org') == 'trust')
    check('trust: other', src.trust(ISSUES[1], None, 'me@x.org') == 'skeptical')
    check('trust: mode', src.trust(ISSUES[1], 'trust') == 'trust')
    text, long = src.file(ISSUES[0], 'skeptical')
    check('file: line', 'Linear issue ENG-1' in text and '|' not in text and 'not moved' in text)
    check('file: fenced', '```' in long and 'Trust: skeptical.' in long[0]
          and not any('```rm' in l for l in long))
    check('kind', S.kind_of(ISSUES[0]) == 'B' and S.kind_of(ISSUES[1]) == 'F')
    f = Fake()
    ok = S.LinearIssues('k', 'ENG', post=f).answer(ISSUES[0], 'Done in abc', 'trust')
    check('answer: trusted, comment then Done', ok and f.calls[-1][2] == {'id': 'u1', 'state': 's1'})
    f = Fake()
    check('answer: skeptical, comment only', S.LinearIssues('k', 'ENG', post=f).answer(ISSUES[0], 'x')
          and len(f.calls) == 1)
    check('answer: comment fails', not S.LinearIssues('k', 'ENG', post=Fake({'comment'})).answer(ISSUES[0], 'x'))
    check('api key: none', S.api_key('no-such-login-f562', project='x') is None)
    # F566: the [run] linear_watch setting
    check('setting: off', S.setting_of(False) is None and S.setting_of('') is None and S.setting_of({}) is None)
    check('setting: team', S.setting_of('ENG') == {'team': 'ENG', 'label': '', 'trust': 'skeptical', 'login': 'linear'})
    check('setting: table', S.setting_of({'team': 'ENG', 'label': 'agent', 'trust': 'trust'})['trust'] == 'trust')
    book = {'seen': ['u2'], 'filed': {}}
    check('pending: unseen only', [i['id'] for i in S.pending(src, book)] == ['u1'])
    check('pending: failure', S.pending(S.LinearIssues('k', 'ENG', post=Fake({'issues'})), book) is None)
    book = {'seen': [], 'filed': {'F1': {'id': 'u1', 'trust': 'trust'}, 'F2': {'id': 'u2', 'trust': 'skeptical'}}}
    f = Fake()
    done = S.answer_landed(S.LinearIssues('k', 'ENG', post=f), book, ['- [x] **F1** did it'], lambda t: 'abc')
    check('answer landed: closed only', done == ['F1'] and list(book['filed']) == ['F2'])
    check('answer landed: text', any(c[2].get('body') == 'Task F1 landed in abc.' for c in f.calls))
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'linear.json'
        check('book: missing', S.read_book(p) == {'seen': [], 'filed': {}})
        S.write_book(p, {'seen': ['u1'], 'filed': {'F1': {'id': 'u1'}}})
        check('book: round trip', S.read_book(p)['filed']['F1']['id'] == 'u1')
    if fails:
        sys.exit(1)


main()
