# B1075 make the shared branch pass the gate

- CI failure (run 45466277726, sha 3a442f44): tests/test_home_service.py "one line: Home's link" expected the old ttyd wording ("no terminal tab: ttyd is not installed"), code says "ttyd is not installed, so a chat cannot show its session". Only fails where ttyd is missing (CI).
- Already fixed on main by c80f474b (B765), after the failing CI runs; cfd8f6e9 has test and code agreeing.
- Ran the whole gate locally on cfd8f6e9: all suites pass.

**Not verified**: the no-ttyd path locally (ttyd is installed in /usr/bin here); the next CI run on main will show it.
