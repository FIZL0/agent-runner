# F733f Review entry contents

Done before F733e: F733e's note says it waits on F733f (shared files).

- pitch.approve(pid, only): approve some entries (task ids or change keys); no `only` is Approve all.
- pitch.held_after: an approved change behind an older unanswered one says 'approved, goes up after <title>';
  approve's message and the page say it.
- page_html: Approve all at the top, a state line per entry, each entry's own answers (Approve / Not this / Ask /
  Better) as commands (`_answers`, replaces review.answers_html there).
- CLI: `pitch approve PITCH [ID|KEY ...]`.
- tests/test_pitch.py test_entries: held F5 behind F4, page words, Approve all pushes both. Passes.

**Not verified**
- The Needs you card's Approve button still approves the whole pitch (no per-entry buttons there): the page's
  buttons are in 070-plan.js, not this task's files; the Review tab (F733d) is where entries get buttons.
