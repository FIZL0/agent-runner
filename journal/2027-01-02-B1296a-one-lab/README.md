# B1296a: one Lab when the project has its own

The wip/B1296a attempt was based on a main from before B1310. It changed the old /lab/here and /lab/x/ relay, and B1310 has since removed both. I kept only its idea (`own_tool`) and did not bring its files over.

- adapter() already finds tools/lab/adapter.py on main (B1310 added it); the new test pins it.
- The built-in Lab card now comes from `labHTML()` in the Tools page (B1337/B1310), not from /lab/here. So the fix is in two places:
  - `web_lab.own_tool()`: `here()` is false when runner.toml's [run.tools.lab] has a page.
  - the page: a new `099-labown.logic.js` `labOwnTool(tools)`, and 130-tools.js skips `labHTML()` when it is true. These page files are outside the brief's file list. They were needed because the card is drawn there now.

Before (main): see before.txt, both new checks FAIL. After: tests/test_web_lab.py and tests/test_page_js.py pass.

**Not verified**: a screenshot of iFizBox's real Tools page under Runner Home. This machine's Home setup was not opened for it; the logic is covered by the node test.
