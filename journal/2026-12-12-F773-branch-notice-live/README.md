# F773 branch notice, live

- No branch tab existed in the run app; drew each lane branch main has moved past as its own section of Tasks
  (Work), titled "Branch NAME · N", open by default, with branch_notice.html (then lane_notice) inside (new `agent_runner/web_lanes.py`,
  snapshot key `lanes` via web_snapshot.with_extras, page part `page/146-lanes.js`, one line in 145-work.js).
- Buttons work: Bring in one (oldest commit), Pick commits (checklist + Bring in picked), Bring in all: each files a
  task with `plan add F` using `branch_notice.bring_in_task`. Lane reads cached 30 s.
- First try: section drawn folded (WORK_OPEN), so the notice was hidden; now opened by default.
- tests/test_web_lanes.py: rows, refusals, and the live page in headless Chromium (notice seen, Pick opens the list,
  Bring in all files the task). Shots (F773_SHOTS=dir): shots/notice-390.png, pick-390.png, notice-1280.png, notice-1280-dark.png;
  no sideways scroll. Covers T90's skipped check (notice seen in the live branch tab).

**Not verified**: none.

## Second attempt (after C90a)
- wip/F773 did not merge: C90a renamed lane_notice/lanes to branch_notice/branch_queue and the notice class to
  `branch-notice`. Brought the wip work over, web_lanes.py now imports branch_notice and branch_queue (B1113), the
  page and the test look for `.branch-notice`. `import agent_runner.web` works; test_web_lanes passes; shots retaken.
- Review: the fold point is not a bug (WORK_OPEN is only the default; a person's fold is kept in S.workOpen). The section in Work stands in for a branch tab, which the app does not have.

Retry (2026-12-12): restored from wip/F773-2 unchanged; its gate failure was main test_control (fixed by B1123). Review: failed branch reads are no longer cached. The run app has no per-branch tab; the notice sits in the branch section of Work.

## Retry on fresh main (attempt 4)
Took the code from wip/F773-3 file by file onto current main (no conflicts; web_lanes.py already imports branch_queue and branch_notice). test_web_lanes passes; `import agent_runner.web` works. Shots retaken on this base (F773_SHOTS), notice seen, no sideways scroll at 390/1280.
Review: no per-branch tab exists, so the branch's section of Work is its tab; bring-in buttons were kept as the notice's own buttons (F738) already are part of it.

**Not verified**: "Bring in one" is not pressed by the live test (Pick and Bring in all are).
