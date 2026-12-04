# F651 Concept full page: Download button

- conceptDownload(n) in agent_runner/page/140-plan.js: an icon link (class cfdl) to the options page copy (n.frame) with
  `download="<id>-<title-slug>.html"`, placed in .cfpage just before the X. Defined after conceptFrame so the
  existing F557 test's extraction of conceptFrame still includes it.
- CSS in 070-plan.css: absolute, top like .cfclose, right = X's offset + 44px + gap.
- tests/test_concept_download.py runs conceptFrame in node and checks the link, filename and order.

**Not verified**
- Clicking it in a real browser and opening the saved file: no concept with a frame on a local server set up here;
  if the options page loads assets by relative URL, the saved copy would lack them.
- The exact pixel placement next to X (44px assumes the tap-size icon on touch; on desktop the X is 36px, so the gap is a bit wider).

Next: shot a full page with a concept to check the placement.
