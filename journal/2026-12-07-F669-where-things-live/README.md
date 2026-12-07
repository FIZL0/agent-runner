# F669: Run app: where things live (Needs you first) and plainer screen words

Built concept K41's approved option: B's sidebar plus C's phone tab bar, with the word list.

What I did
- Sidebar (040-chats.js, 030-shared.logic.js): NAV is now the list of known views; NAV_TOP draws Needs you, Running now,
  Up next, Done, Goals; a Talk row sits under the Chats heading; Devices and Settings at the foot under the machine row
  ("3 at once" instead of "3 slots"). Needs you has one count (needsCount: items, chat questions, concepts to pick that
  have no item of their own, counted once).
- Status and History are views again (viewOf maps only agents/activity to status): Running now = statusHTML, Done =
  historyHTML. Up next (the old Work page, 145-work.js) leaves out Now, Pull requests, Landed and the run bar
  (WORK_ELSEWHERE); those live on Running now and Done. The run bar (Run card and usage) stays on top of Up next too:
  Lazyrunner's run keys press its buttons there (test_lazy_hints caught it once I had moved it off).
- Needs you page (homeHTML): Needs you first, then concept cards with no item, then the Running now / Up next summary,
  the box and chips. Greeting and the big Talk button are gone (Talk is in Chats and in the tab bar).
- Phone tab bar: new 152-tabbar.js/.css, a #tabbar nav in web_page.html, drawn from render(). Hidden in a chat, on
  Talk, on Runner Home's own page, and on a wide screen (@container min-width 760px).
- Concepts has no sidebar row: the button stays in the DOM but is hidden outside Lazyrunner, whose [6] key presses it
  (test_lazy requires that panel). Decision: keep Lazyrunner working over removing the view.
- Words: Older chats (Quiet), On hold (Parked section), Set aside (Shelved), Finishing up (Merging), Running past usage
  limit (Caps forced, via PLAIN_SAY in runPill), What changed (Since my last look), Devices, Running now, Up next, Done.
  Server words (ui_model) unchanged; the page maps them.
- GLOSSARY On screen lines, the Tab bar term, STYLE.md Words rules, REFERENCE paragraph, CHANGELOG.
- Tests updated for the new order and words; test_web_work_swipe got more queue rows (Up next alone was too short to scroll).

What went wrong
- My first bash commands ran in the main checkout (/home/rycs/repos/agent-runner) and one python edit changed
  040-chats.js there. I moved that diff into the worktree with git apply and reversed it in main with git apply -R; main
  was clean afterwards.
- test_web_home's need popup test once failed with a truncated JSON (node's process.exit after a 16 KB console.log on
  a pipe, under load); it passed on rerun. Filed as a follow-up.

Checks
- All tests/test_web*.py, test_lazy, test_page*, test_demo, test_login_again pass.
- Screenshots at 390 and 1280 of a stubbed page: no sideways overflow; sidebar and tab bar look right.

**Not verified**
- Lazyrunner layout by eye with Devices/Settings now in the foot container (its CSS orders rows within one container):
  test_lazy passes, no screenshot taken in lazy mode.
- A real phone (Home Screen app safe area under the tab bar): no device used; checked in headless chromium only.

Next: if Up next feels empty without Now, consider a small "Running now" summary line at its top.
