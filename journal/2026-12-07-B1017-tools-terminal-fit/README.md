# B1017 Tools terminal hides the last lines

Next: try it by hand on a phone with the keyboard open.

## Cause (reproduced)
The Tools terminal's ttyd runs with the session settings (`lineHeight`, `ar-box` font) but, unlike a chat's page, gets
none of session_frame's refit script. ttyd fits once, before the line height takes effect, so rows are fitted with a
15px cell and then drawn at 22px: more rows than the frame shows.

Before (ttyd 1.7.7 with `ttyd_options('dark')`, headless chromium, a probe printing rows / drawn px / viewport px):
`rows=11 screenH=242 vpH=213`, `rows=20 440 > 353`, `rows=31 682 > 553` (5 of 6 heights overflowed).

## Fix
`tools_terminal.with_fit` puts a small script in ttyd's page as the run app serves it: refit when the drawn rows outgrow
the viewport (on each render), when fonts load, on resize and on a ResizeObserver of the container. Not session_frame's
whole HEAD: it routes keys and wheel to the chat page's handlers.

Tried and failed: scheduling the refit with requestAnimationFrame: headless virtual time never ran it (test still
failed); setTimeout works.

After: tests/test_tool_terminal_frame.py `test_rows_fit_the_frame` passes at 300/440/640 (e.g. 22 rows 484px in 497px).

## Not verified
- By hand on desktop and a phone (keyboard open): no person/phone here; headless chromium check stands in.
