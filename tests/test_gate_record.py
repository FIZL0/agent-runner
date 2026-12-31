"""F926: the gate record (.runner/gates.jsonl) the gate pool writes, and the waste watcher reading its minutes."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import gate_pool as G  # noqa: E402
from agent_runner import waste_work as W  # noqa: E402


def _lines(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text().splitlines()]


def t_pool_writes():
    root = Path(tempfile.mkdtemp())
    cmd = lambda e, d: ('echo "== tests/test_a.py"; echo "== tests/test_b.py"; echo "FAILED or timed out: tests/test_b.py"; exit 1'  # noqa: E731
                        if e == 'bad' else 'exit 3' if e == 'early' else 'echo "== tests/test_a.py"')
    p = G.GatePool(root, cmd, size=3, can_start=lambda: True)
    for e in ('ok', 'bad', 'early'):
        p.start(e)
    for e in ('ok', 'bad', 'early'):
        p.result(e, 10)
    recs = {r['entry']: r for r in _lines(root / 'gates.jsonl')}
    eq(sorted(recs), ['bad', 'early', 'ok'], 'one line per gate')
    eq(recs['ok']['result'], 'pass', 'result kept')
    eq(recs['bad']['suites'], ['tests/test_a.py', 'tests/test_b.py'], 'suites run')
    eq(recs['bad']['first_failed'], 'tests/test_b.py', 'first failing suite')
    eq([recs['bad']['no_tests'], recs['early']['no_tests']], [False, True], 'a gate failed before any test is told apart')
    r = recs['ok']
    check(r['end'] >= r['start'] and r['minutes'] >= 0 and r['depth'] >= 1 and r['gate'] >= 1, 'times, depth, gate', r)


def t_waste_reads_minutes():
    d = Path(tempfile.mkdtemp())
    now = 1_800_000_000.0
    rec = d / 'gates.jsonl'
    rows = [{'entry': 'F1', 'start': now - 3000, 'end': now - 1200, 'minutes': 30.0, 'depth': 2, 'result': 'pass',
             'no_tests': False},
            {'entry': 'F2', 'start': now - 600, 'end': now - 540, 'minutes': 1.0, 'depth': 4, 'result': 'fail',
             'no_tests': True},
            {'entry': 'old', 'start': 0, 'end': 10, 'minutes': 999.0, 'depth': 9, 'result': 'pass'}]
    rec.write_text('\n'.join(json.dumps(r) for r in rows) + '\nnot json\n')
    s, _ = W.check('r', '', now, None, rec)
    eq(s['gate_minutes'], 31.0, 'gate minutes from the record, the old line out of the window')
    eq(s['no_tests'], 1, 'gates that failed before any test ran')
    eq(s['deepest'], 4, 'deepest stack from the record')
    s2, _ = W.check('r', '', now, None, d / 'none.jsonl')
    eq(s2['gate_minutes'], 0.0, 'no record: minutes from run.log as before')
    check('failed before any test' in W.line(s), 'the line says it')


sys.exit(report([t_pool_writes, t_waste_reads_minutes]))
