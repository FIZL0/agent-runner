# T321: real agy check of F920's used-up pool fallback

First try: no `agy` CLI on this machine, so blocked. Reopened once agy was installed and signed in.

Second try:
- `agy login --status` -> signed in (exit 0). `agy usage` -> 4 rows (Gemini weekly 98%, five-hour 92%;
  Claude and GPT 100%, no reset time).
- Real output through `antigravity.read_usage` + `cap`: parsed all 4 rows; no pool capped, so `cap` is None
  for a Gemini and a Claude model (no false fallback).
- Same real output with the Gemini five-hour row set to 0%: `cap('gemini-3-pro')` gives the real reset
  (2027-01-01T05:27Z, "Antigravity Gemini Models used up till ..."); `cap('claude-sonnet-4-5')` is None, so only the
  used-up pool parks antigravity. (The tier name `opus` maps to a Gemini model on agy, so it is capped too: intended.)
- `tests/test_fallback.py` passes. No code change.

**Not verified**: a truly used-up pool (the account has usage left; used it up would take spending its quota);
the 0% row was edited into real `agy usage` text instead. Not run through a live session end (`antigravity_due`),
covered by test_fallback's fakes.
