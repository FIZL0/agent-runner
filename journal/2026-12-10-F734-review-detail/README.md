# F734 Review tab detail page

Earlier: blocked on F733 (since landed). A first attempt's commit went to the main checkout by mistake and was
undone with reset --soft to its prior head.

Done in this session, after F733f and F733e (same files):
- Short title: agents write "title" (60 chars at most) in their pitch part (brief.PITCH_PROMPT); part_problem
  refuses a longer one; pitch.short_title uses it, else the task's title cut to 60.
- The approval page (the detail page): entries named by short title, the page title has no pitch id, the diff is
  folded per file (review.files_diff_html), each entry's Approve / Not this (F733f).
- Needs you item text: short titles; a held approval is named by title, not by pitch id.
- tests/test_pitch.py test_titles; test_order's wording check updated.

Not built (why the result is partial):
- The Review tab's list in the run app, and dropping the Reply/Chat/Open buttons on the approval card: the Review
  tab is F733d (open, files agent_runner/page/**), and the buttons live in 070-plan.js / 010-plan.logic.js. Dropping
  Open before the tab exists would leave no way to reach the detail page. Next: F733d builds the tab with the list
  linking to this page, and drops those buttons there.

**Not verified**
- The page's look at phone width: not screenshotted (only the heading, title and diff folds changed; the CSS is the
  page's existing one). `run shot` on a page written by the test would check it.
