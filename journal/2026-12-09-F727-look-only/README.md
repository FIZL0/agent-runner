# F727 look-only mode for a stopped project

Found that the look-only machinery already exists: opening a stopped project from Home starts its page-only
process (F402b1/b2: full run page, chats, plan, answers; no slot, task or merge) and the off page turns into the
app once it answers. What was wrong was the wording: the off page said "answer it once the run is up" and the
walkthrough said the same, and the button said "Start run".

Done: the off page says its page opens here to look around, chat and answer, with nothing started until
Start work; its button is "Start work" (`startWorkBtn`); Needs you rows say "answer it on its page, no run needed";
the walkthrough's Needs you and chat lines say so too.

**Not verified**: a real stop-then-open-from-Home by hand in a browser (the page-only switch-over is covered by
test_page_only / test_home_service; ran test_web_home, test_walk, test_web_walk, test_home_service, test_page_only: pass).
