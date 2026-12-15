# B1164: Tools page ':PORT' link from an https run page

Asked from agent-lab B10: the Lab's Use link (`page = ":8851"`) was built as `http://<host>:8851` even on the https
run page, so a phone could not open it.

## Before (main's code)
`tests/test_web_toolpage.py` run on main's 130-tools.js failed (before.txt):
`FAIL an https run page opens it through its own origin: got 'http://box.ts.net:8851'` (and the same under Runner Home).

## Fix
- `agent_runner/web_toolpage.py`: `/toolpage/<PORT>/<rest>` on the run page passes requests on to 127.0.0.1:PORT,
  only for ports some device's or runner.toml tool's ':PORT' page names; first request uses the run token (?t=), which
  sets an HttpOnly cookie made from the token; the token is never passed on. Reuses web_lab's streaming forward.
- `web.py`: the route beside web_lab's, GET and POST.
- `130-tools.js` pageAt: on an https page, `:PORT` becomes `<page address>/toolpage/PORT/?t=<token>` (relative to the
  page, so it works under Runner Home's /p/<project>/ too). http pages keep the direct link.

## After
Same test passes (after.txt). Live: a run page server proxied the real running agent-lab Lab on :8851: page 200, its
`snapshot` request 200 with the token and with the cookie only.

## Not verified
- On a phone over the real Tailscale https address: no phone here; the person checks (skipped-check --by device).
- A tool page that uses root addresses ('/x') would miss the prefix; the Lab's run page uses relative ones.
- A tool page with its own non-default token gets no `t` passed on.
