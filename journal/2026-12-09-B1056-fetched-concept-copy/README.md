# B1056: concept question card frames a fetched copy when none is on disk

- Reproduced: new test `test_fetched_copy_b1056` (DECIDE naming K27, claude.ai link, no copy) failed on main's code (4 checks: not framed, not fetched, no copy, no log).
- Fix: `page_copy.fetch_copy` fetches the linked page once per process, saves it as <notes>/concepts/<K id>.html (+ .url), and `chat_question.ask_of` frames it; failure logs in run.log and the card keeps its link. Test passes after.
- Found: claude.ai artifact links answer 200 with the claude.ai app shell (og:title "Claude Artifact"), not the page: the page is drawn in the browser after a login. `fetch_page` rejects that shell, so for claude.ai links the fetch fails and the card still shows the link. So the opentennis K27 case (a claude.ai link) is NOT fixed by part (2); only links to real HTML pages (device site, other hosts) are.
- Part (1) (every control-session publish leaves a local copy) not done: control sessions publish with the Artifact tool directly (guide_topics concepts text), and `plan concept` has no --file; that touches plan.py / guide_topics.py, outside this task's files. Filed as a follow-up.

**Not verified**
- Live check on the opentennis run page: its notes (context/notes) have no concepts/ and no K27 anywhere on this disk, and the link is claude.ai, which cannot be fetched (see above).

## After review
- Gate caught a real network fetch of https://claude.ai/x in tests/test_chat_question.py that saved a claude.ai page and framed it. Now `fetch_page` refuses claude.ai hosts before any network call (they only ever send the app shell or an error page), and a copy is fetched only for a question that names a K id (no more hash-made ids).

## Second attempt (after the merge failed)
- The earlier merge failed on the gate-wide C26 leftover-process check, not on these tests. Brought the wip code over unchanged; re-reproduced: on main's chat_question.py the new test fails 4 checks, with the fix it passes.
- Follow-up for part (1) filed as F719 (the earlier F718 filing never landed).
