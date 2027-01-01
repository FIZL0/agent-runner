# T335: live night check of F925's nightly full test

F925 landed on main at 2027-01-01T01:05 (run.log), after midnight, so the live run
has not yet had a night with the code. No .runner/nightly_full.json exists and no
"nightly full test:" line is in run.log. Blocked until 2027-01-02 to look again:
expect .runner/nightly_full.json with day 2027-01-02 (or a filed B task) and a
"nightly full test:" log line.

**Not verified**: the check itself: it needs a night to pass with F925 running.
