"""B1257: an `after:` field with text behind its id still names the bare id, so the merge queue lets the entry
land once that id is on main, and status says which task an entry waits for."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import plan as P, merge_queue as MQ  # noqa: E402
from agent_runner.ui_model_mqueue import merge_queue_rows  # noqa: E402

fails = 0


def check(name, ok, got=None):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else f'  got {got!r}'))
    fails += 0 if ok else 1


LINE = '- [ ] **B111** fix it | files: a.py | after: B1a (still broken after T5: words, more words)'
f = P.fields(LINE)
check('after: is the bare id', f.get('after') == ['B1a'], f.get('after'))
check('two ids with text', P.fields('- [ ] **X1** t | after: B1a (why), T2 later')['after'] == ['B1a', 'T2'],
      P.fields('- [ ] **X1** t | after: B1a (why), T2 later')['after'])
check('all above kept', P.fields('- [ ] **X1** t | after: all above')['after'] == [P.LAST])
check('all kept', P.fields('- [ ] **X1** t | after: all')['after'] == [P.ALL])
check('files untouched', f.get('files') == ['a.py'], f.get('files'))

on = set()
q = MQ.MergeQueue(on_main=lambda a: a in on)
q.add('B111', after=f['after'])
check('held before B1a lands', q.to_test() == [] and q.held('B111') == ['B1a'], q.held('B111'))
st = {'merge_queue': {'entries': [{'id': 'B111', 'state': 'pending', 'since': None, 'waits': q.held('B111')}],
                      'gates': 1}}
words = merge_queue_rows(st)['rows'][0]['words']
check('status names B1a', 'B1a' in words, words)
on.add('B1a')
check('lands once B1a is on main', [t for t, _ in q.to_test()] == ['B111'])

sys.exit(1 if fails else 0)
