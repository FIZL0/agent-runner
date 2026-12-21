# B1194: R/K task asked for a pick page, landed only SVGs; Ready card showed nothing

## Reproduced (before the fix, on main's code)
- `python3 tests/test_page_asked.py` with main's need_detail.py (new module only, nothing else changed):
  `FAIL the card shows both — got ['docs/img/icon/b.png'] want ['docs/img/icon/a.svg', 'docs/img/icon/b.png']`:
  the ready card drops SVG pictures, which is why R52's card showed nothing (it only added SVGs).
- On main, `done` has no check that ties an R/K task's "concept page / pick buttons" text to a filed page:
  `artifact_refusal` only fires when a concept is already filed (`plan_concepts.concept`), which R52 never did.

## Fix
- `agent_runner/page_asked.py`: `refusal` sends back an R/K task whose plan text asks for a concept page / pick
  buttons / options page when no --artifact, --ready-link, filed concept or kept page exists; `ready_shots` copies the
  pictures the branch added (git diff main...HEAD, added files) into <notes>/asks/ready-ID/ and writes ready-ID.json's
  shots (only when the task did not write its own).
- done.py wires both in. need_detail accepts `.svg` as a picture (sniffed by its leading tag); web.shot now sends
  `Content-Security-Policy: sandbox` so an SVG opened alone runs no script.

## After
- `python3 tests/test_page_asked.py`: all checks passed. need_detail, need_detail_flags, done, done_asks, done_docs,
  concept_pictures, web_shared, web_plan, control_ask suites pass.

## Not verified
- The card's look in a browser with an SVG shot: not screenshotted; the card renders shots as <img> as for PNGs, and
  the test checks the card's data. Whole gate left to `done`.
