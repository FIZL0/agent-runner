# B1040 concept card with no K copy: bare A/B/C, no page

Reported: F702 (concept K48) card under Needs you showed rows "A", "B", "C" with no names and no framed page.
Cause: K48 was filed from a chat with its run page link (/p/agent-runner/concept/chat1814aef45); no
concepts/K48.html exists, and concept_frame / needs_rows only looked for the copy under the K id.
B882's backfill copies by matching a .url's https URL, but chat1814aef45.url holds the relative /concept/ link.

Fix: concept_frame falls back to decide_frame (the copy the url or the words point at); needs_rows reads
option rows from that copy when the K id has none.

Reproduced: new test test_concept_copy_by_url_b1040 failed 3 checks on main, passes after.

**Not verified**: the live run page look by eye (person's screenshot is the before).
