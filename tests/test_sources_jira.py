#!/usr/bin/env python3
"""F563: Jira issues as a task source."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import sources_jira as S  # noqa: E402
from agent_runner.issues import TaskSource  # noqa: E402

fails = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        fails.append(name)


class Fake:
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, body))
        return self.answers.get((method, url.split('.net', 1)[1]), (404, None))


CFG = S.setting_of({'url': 'https://acme.atlassian.net/', 'jql': 'project = APP', 'login': 'jira'})
ISSUE = {'id': '10', 'key': 'APP-7', 'fields': {
    'summary': 'Fix [login] | crash', 'reporter': {'displayName': 'Ann'},
    'description': {'type': 'doc', 'content': [
        {'type': 'paragraph', 'content': [{'type': 'text', 'text': 'It crashes.'}]},
        {'type': 'bulletList', 'content': [{'type': 'listItem', 'content': [
            {'type': 'paragraph', 'content': [{'type': 'text', 'text': 'step one'}]}]}]}]}}}


def main():
    check('setting: off', S.setting_of(None) is None and S.setting_of({'url': 'https://x'}) is None
          and S.setting_of({'url': 'http://x', 'jql': 'a', 'login': 'j'}) is None)
    check('setting: defaults', CFG == {'url': 'https://acme.atlassian.net', 'jql': 'project = APP', 'login': 'jira',
                                       'done': 'Done', 'trust': 'skeptical'})
    src = S.JiraIssues(CFG, 'a@b.c', 'tok', Fake({}))
    check('is a TaskSource', isinstance(src, TaskSource))
    check('auth header', src.headers['Authorization'] == 'Basic YUBiLmM6dG9r')
    check('no answer: None', src.new_items() is None)

    f = Fake({('POST', '/rest/api/3/search/jql'): (200, {'issues': [ISSUE]})})
    src = S.JiraIssues(CFG, 'a@b.c', 'tok', f)
    items = src.new_items()
    check('search: jql ordered', f.calls[0][2]['jql'] == 'project = APP ORDER BY created ASC')
    it = items[0]
    check('item', it['key'] == 'APP-7' and it['url'] == 'https://acme.atlassian.net/browse/APP-7'
          and it['author'] == 'Ann' and 'It crashes.' in it['body'] and '- step one' in it['body'])
    text, long = src.file(it, src.trust(it))
    check('file: skeptical by default', src.trust(it) == 'skeptical' and 'not moved' in text)
    check('file: safe title', '|' not in text.split('https')[0] and '[' not in text)
    check('file: body fenced', '~~~~ issue body' in long and long[-1] == '~~~~')
    text, _ = src.file(it, 'trust')
    check('file: trusted moves', 'moved to Done' in text)

    tr = '/rest/api/3/issue/APP-7/transitions'
    f = Fake({('POST', '/rest/api/3/issue/APP-7/comment'): (201, {}),
              ('GET', tr): (200, {'transitions': [{'id': '11', 'name': 'Start', 'to': {'name': 'In Progress'}},
                                                  {'id': '31', 'name': 'Close', 'to': {'name': 'Done'}}]}),
              ('POST', tr): (204, None)})
    src = S.JiraIssues(CFG, 'a@b.c', 'tok', f)
    check('answer skeptical: comment only', src.answer(it, 'skeptical', 'Landed.\n\nThanks') and len(f.calls) == 1)
    check('comment is ADF', len(f.calls[0][2]['body']['content']) == 2)
    check('answer trusted: transition by status', src.answer(it, 'trust', 'Landed.')
          and f.calls[-1] == ('POST', 'https://acme.atlassian.net' + tr, {'transition': {'id': '31'}}))
    check('transition: none matches', src.transition('APP-7', 'Nope') is False)

    from agent_runner import secret_logins as L
    old = L.get, L.password
    L.get = lambda n: {'user': 'a@b.c'}
    L.password = lambda n, lg, p: 'tok'
    try:
        s = S.from_login(CFG, 'proj', Fake({}))
    finally:
        L.get, L.password = old
    check('from_login: email and token', s.headers['Authorization'] == 'Basic YUBiLmM6dG9r')

    # F565: the run loop's look
    a = {'key': 'APP-1'}
    b = {'key': 'APP-2'}
    check('pending: unseen and not named', S.pending([a, b], {'APP-1'}, '') == [b]
          and S.pending([a, b], set(), '- [ ] **F9** Jira issue APP-2: "x"') == [a])
    check('landed text', S.landed_text('F9', 'abc1', '') == 'Task F9 landed in abc1.'
          and 'no code change. Its line: why' in S.landed_text('F9', '', '- [x] **F9** why'))
    f = Fake({('POST', '/rest/api/3/issue/APP-7/comment'): (201, {})})
    src = S.JiraIssues(CFG, 'a@b.c', 'tok', f)
    book = {'seen': ['APP-7', 'APP-8'], 'filed': {'F9': {'key': 'APP-7', 'trust': 'skeptical'},
                                                   'F10': {'key': 'APP-8', 'trust': 'skeptical'}}}
    got = S.answer_landed(src, book, ['- [x] **F9** done', '- [ ] **F10** open'], lambda t: 'abc1')
    check('answer_landed: closed task only', got == ['F9'] and list(book['filed']) == ['F10']
          and f.calls[0][2]['body']['content'][0]['content'][0]['text'] == 'Task F9 landed in abc1.')
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'jira.book'
        check('book: empty when missing', S.read_book(p) == {'seen': [], 'filed': {}})
        S.write_book(p, book)
        check('book: round trip', S.read_book(p) == book)

    if fails:
        print(f'{len(fails)} failed')
        sys.exit(1)
    print('all ok')


main()
