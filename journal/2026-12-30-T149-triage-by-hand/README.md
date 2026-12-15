# T149 Triage the Try these by hand list

The list (.runner/outcome/by-hand.json, main checkout's runner state, not in git) held 13 checks; now 10.
Backup: .runner/outcome/by-hand.before-T149.json.

- Dropped F808 "live run page look": vague, and the Wait for… button on queued rows is covered by tests/test_plan_menu.py.
- Merged F764 (lab opens through Runner Home on a phone) into F752's dictation check: one phone visit does both.
- Merged T49 (old chat stays still while loading, on a phone) into B1130's iPhone chat check.
- No shared tool here fits the rest: iphone15 is iFizBox's test phone (not for this project), t490 does not cover phone, passkey, reboot or sign-in checks.

**Not verified**: none of the remaining checks were run (they need a person: phone, mic, passkey, reboot, Google sign-in).
