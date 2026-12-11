"""T88: the lab's busy fixture with one outcome card whose task report is long markdown (B1086's case)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agent_runner import outcome_report as R  # noqa: E402

REPORT = """Outcome cards now show a short summary on the card and the whole report behind **Press for details**, rendered from markdown instead of one long raw block.

**What changed**
- `outcome.card` gives `said` as the report's first paragraph, cut at 200 characters, in plain words.
- The popup shows the whole report under *Report*: paragraphs, bullet lists, numbered steps, **bold** and `code`.
- A report that says no more than its summary gets no Report section.

**How it was checked**
1. Reproduced on main: the card's text held `**`, `- ` and raw tags on one line.
2. Added `test_report_markdown` to tests/test_outcome_landed.py; it failed before and passes now.
3. Ran the whole gate: every suite passed.

**Not verified**
- The popup's look with a real report on a phone; this screenshot covers it.
- Very long code spans that do not wrap, such as agent_runner/outcome_report.py::needs_details_with_a_long_name_here.
"""

snap = json.loads((ROOT / 'tests/fixtures/lab/busy.json').read_text(encoding='utf-8'))
need = json.loads(json.dumps(snap['needs'][0]))
need.update({'label': 'OUTCOME', 'id': 'F696', 'title': 'outcome cards render the task report', 'what': R.short(REPORT),
             'ask': R.short(REPORT), 'ask_short': R.short(REPORT), 'options': [], 'url': '', 'concept': ''})
need['detail'].update({'said': 'Check', 'title': need['title'], 'summary': R.short(REPORT), 'question': '',
                       'notes': [], 'report': R.to_html(REPORT)})
snap['needs'] = [need]
out = Path(__file__).with_name('fixture.json')
out.write_text(json.dumps(snap), encoding='utf-8')
print(out)
