# F812 plan concept --lab

- `plan concept "T" --file PAGE --lab` (or `--page /concept/<ID>`): keeps the page's copy, writes `<notes>/concepts/<ID>.lab`
  (plan_concepts.lab_mark) and `<ID>.url` = `/lab`; the build waits on `/lab`, so the Concepts card links the lab.
- `--lab` with only a claude.ai URL is refused (exit 2): the lab needs a local copy to open.
- Test: tests/test_plan_concepts.py test_concept_lab_f812 (marker, url, waiting row, web_lab.concept_page prefers it).
- F811's skipped check: ran the real agent-lab (~/repos/agent-lab, F30 present) `python3 -m lab --page x.html`; /lab?t=t served the page shell. Starts take ~5s.

**Not verified**: the run page card clicked in a browser (the link value is checked in the test, not by a screenshot).
