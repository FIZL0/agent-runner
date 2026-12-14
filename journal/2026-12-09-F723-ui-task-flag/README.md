# F723 UI task flag

Found the work already done by F677: `plan add/edit --ui/--no-ui` writes `| ui: yes`, and `plan.ui_task`
reads only that mark or `files:` globs (no word guessing). tests/test_plan_ui.py covers add --ui, edit, --no-ui
and a task without the mark (words alone no longer count). No code change; tests live in test_plan_ui.py rather
than test_plan.py, which is fine.

**Not verified**: none.
