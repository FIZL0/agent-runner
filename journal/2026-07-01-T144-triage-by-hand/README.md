# T144: triage the Try these by hand list

The list (.runner/outcome/by-hand.json, runner state, not in git) held 12 checks; the limit is 10.
Copy kept as .runner/outcome/by-hand.before-T144.json.

- Dropped B1091 (Work tab chips jump to their section): a headless test already covers it
  (tests/test_web_work_upnext.py, B1058); I ran it here and it passed.
- Dropped T139 ("pressing a bring-in button live"): it is a leftover piece of a check, not a check for a person,
  and doing it files a real task.
- No duplicates: the remaining 10 are about different things. None can run on t490 or the iPhone tool
  without a person (real mic, sign-ins, reboot, push taps).

Now 10 checks.

**Not verified**: none.
