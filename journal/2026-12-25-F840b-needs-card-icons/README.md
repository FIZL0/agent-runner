# F840b: Needs you card, clean and icon-led

## What I did
- `agent_runner/runner_decides.py`: the Runner decides action. On a DECIDE or concept card it answers the task with
  its recommended option (a concept's from its page's options) and a note asking the agent to say in its journal and
  summary (what /since shows) that the runner decided; with no option marked it sends "Runner decides: go with your
  best pick" with a note. Refused on other cards, pick sheets and gone cards.
- Control `need_runner` in `RUN_CONTROLS` (fn `need_runner` in `ROW_FNS`), so the row's `acts` carry it and the
  page's one `data-ctl` handler sends it.
- Page: `071-needcorner.js/.css`: Later (clock) and Runner decides (the favicon's mark, until R52 picks an icon) as
  muted icon buttons in the card's top right, with aria-label and tooltip; also before Close in the open card / sheet.
  Later is out of the button rows (`restBtns`, the concept pick's icons).
- DECIDE options keep `plus`/`minus` from the ask file (`need_detail._options`, `need_answers`); a DECIDE whose
  options carry them draws the lettered option rows with "+ … · − …" as each row's grey line.
- Details stay folded: the card already says "Press for details" and opens them on tap (no change needed).
- Style rule in docs/style/parts.md; glossary term "Runner decides".

## Checks
- tests/test_runner_decides.py: recommended answer sent, best-pick fallback, concept's page recommendation, refusals,
  and a node check of the corner icons' labels.
- Updated test_ui_model_controls (new control in the lists) and test_web_home (Later left the option-pick icons).
- Screenshots via tools/lab.py with a fixture made from busy.json (DECIDE with +/- lines and need_runner, a READY
  card): phone-390.png and desk-1280.png here; dark phone also looked at. No sideways overflow.

## Not verified
- Runner Home's own All projects card (one card per project with Answer) is unchanged: it has no per-item Later;
  the project's run page under Home gets the new card. Not judged by a person.
- The READY card in the shot is the fixture's CONFIRM row relabelled, so its words are the fixture's.
- That the agent really writes "runner decided" in its journal and /since: it is asked to in the note; not run end
  to end with a live agent session.
