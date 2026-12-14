# B1152: Tools page says "Could not reach the run page" in a headless browser

## Reproduced (before, on main's code)
- Live run page, `run shot <url>#tools --width 390`: shot shows "Could not reach the run page to read the tools." with Try again (1280 shot that time was fine: it is a race).
- Probe (/tmp/b1152probe.py, CDP, fetch wrapped): failing loads log `tools?t=… THROW TypeError: Failed to fetch 3ms` and `access?… THROW` too. Chromium's net-log of a failing load holds no request for /tools at all at start: the read is dropped inside the browser before it is sent (made from `placeLoad()` while the page is still starting), not by the server. Server burst test: 40 parallel curls all 200 (listen backlog 5 only delays).
- Main's code, fresh WebServer on a fake repo, 12 headless loads of `#tools`: **4 of 12 loads showed the error** (check fails on main).
- tests/test_web_tools_retry.py on main's 130-tools.js: 3 FAILED (no second read).

## Why B1049's check missed it
B1049 was the Needs digest card on Home; its check was a headless shot of Home, which never reads /tools. The drop only hits a load that opens on #tools, and only some of the time.

## Fix
`loadTools` asks once more after 0.7 s when the read throws (no answer at all); the error shows only if the second read fails too. An answer that is an error (not ok) is shown at once as before.

## After
- Same 12 headless loads with this branch: **0 of 12 showed the error**.
- tests/test_web_tools_retry.py passes; test_web_tool_buttons passes.

## Not verified
- `--click [data-tool="load"]` on the live page: the live run page still serves main's code until this lands; the Try again button itself was seen in the before shot.
- Why chromium drops the start-up fetch: not found (net-log shows no request); the retry covers it whatever the cause.
