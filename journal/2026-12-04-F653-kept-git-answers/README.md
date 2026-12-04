# F653 keep git answers between runs (Windows)
- config.py: toplevel()/main_checkout() answers saved to %LOCALAPPDATA%/agent-runner/git-answers.json on Windows (AGENT_RUNNER_GIT_ANSWERS overrides; "" turns off). Read once per process; an answer whose top lost .git is asked again; a broken file is ignored.
- tests/test_config.py: test_kept_git_answers_f653 (second "run" calls no git).

**Not verified**: the 4.4 s saving on the Windows work laptop (no Windows machine here).
Next: measure the picker's first open on the laptop.
