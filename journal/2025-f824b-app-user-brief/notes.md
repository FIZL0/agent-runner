# F824b app-use brief

Added agent_runner/brief_app_user.py (reads the task plan line, tags (app use), builds app_user.brief from [app_user]; says to block when the project has no block) and a 3-line hook in brief.py after the bug prompt. Test tests/test_brief_app_user.py; test_brief.py still passes.

**Not verified**: a real app-use session end to end (no project here has an [app_user] block).
