# F773 branch notice, live

- No branch tab existed in the run app; drew each lane branch main has moved past as its own section of Tasks
  (Work), titled "Branch NAME · N", open by default, with lane_notice.html inside (new `agent_runner/web_lanes.py`,
  snapshot key `lanes` via web_snapshot.with_extras, page part `page/146-lanes.js`, one line in 145-work.js).
- Buttons work: Bring in one (oldest commit), Pick commits (checklist + Bring in picked), Bring in all: each files a
  task with `plan add F` using `lane_notice.bring_in_task`. Lane reads cached 30 s.
- First try: section drawn folded (WORK_OPEN), so the notice was hidden; now opened by default.
- tests/test_web_lanes.py: rows, refusals, and the live page in headless Chromium (notice seen, Pick opens the list,
  Bring in all files the task). Shots (F773_SHOTS=dir): shots/notice-390.png, pick-390.png, notice-1280-dark.png;
  no sideways scroll. Covers T90's skipped check (notice seen in the live branch tab).

**Not verified**: none.
