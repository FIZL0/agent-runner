# F824d app user privacy
Added agent_runner/app_user_privacy.py: shots folder under git-ignored .runner/app-use-shots, clear() after a pass,
check_commit()/refused() for done to refuse screenshot paths, quotes()/scrub() for account text in the report. Tests pass.
**Not verified**: the call from done.py / the pass's end is not wired here (done.py is outside this task's files); a later part wires it.
