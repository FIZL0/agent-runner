"""B1120: a concept's pick list is its declared options (pick-links, `plan concept --options`, the page's pick
buttons), never the page's section headings; approving one records that option's name."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, FAILED  # noqa: E402

from agent_runner import ui_model_concept as UC  # noqa: E402
from agent_runner import web_pick  # noqa: E402

PAGE = ('<h1>Cydia icons</h1><p>intro</p><h2>Before and after: Browse &gt; Categories</h2><p>x</p>'
        '<h2>All 13, A and B</h2><p>y</p><h2>Next to Cydia\'s own, at row size and larger</h2><p>z</p><h2>Pick</h2>'
        '<p><a class="btn" href="https://h.ts.net/pick?id=K20&amp;k=abc&amp;o=A">Use set A (recommended)</a> '
        '<a class="btn" href="https://h.ts.net/pick?id=K20&amp;k=abc&amp;o=B">Use set B</a></p>')
BARE = PAGE.split('<h2>Pick</h2>')[0]


def main() -> None:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'K20.html'
        p.write_text(PAGE, encoding='utf-8')
        got = UC.concept_options(str(p))
        eq([o['name'] for o in got], ['Use set A', 'Use set B'], "the page's pick buttons, not its headings")
        eq([o['rec'] for o in got], [True, False], 'the button that says recommended')
        q = Path(d) / 'K21.html'
        q.write_text(BARE, encoding='utf-8')
        UC.declare_options(str(q), ['Set A (recommended)', 'Set B'])
        got = UC.concept_options(str(q))
        eq([o['name'] for o in got], ['Set A', 'Set B'], 'exactly the two declared options')
        eq([o['rec'] for o in got], [True, False], 'declared recommended')
        r = Path(d) / 'K22.html'
        UC.declare_options(str(r), ['A', 'B'], ['A', 'B'])  # pick-links before the page is published
        r.write_text(PAGE, encoding='utf-8')
        eq([o['name'] for o in UC.concept_options(str(r))], ['Use set A', 'Use set B'], 'pick-links letters take the buttons\' labels')
        # approving B records its name
        web_pick._concept_of = lambda tid: ('K21', 'F9')
        web_pick.U.concept_copy = lambda cid: str(q)
        argv, said = web_pick._concept_pick('K21', 'b')
        eq(argv, ['plan', 'approve', 'K21', 'Set B'], 'approval records the option name')
        check(web_pick._concept_pick('K21', 'C') is None, 'C is no option')
        # the run page's card: its answers are the declared names, and an answer's value is the name approved
        from agent_runner import ui_model_need as N
        ans = N.need_answers({'label': 'CONCEPT', 'copy': str(q), 'concept': 'K21'})
        eq([a['value'] for a in ans], ['Set A', 'Set B'], 'card answers are the option names')
        s = Path(d) / 'K23.html'  # declared with no page copy yet
        UC.declare_options(str(s), ['Tabs', 'Drawer'])
        eq([o['name'] for o in UC.concept_options(str(s))], ['Tabs', 'Drawer'], 'declared options with no page copy')
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()
