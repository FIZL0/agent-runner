# B995: links in the chat history

- Reproduced: added `test_links` in tests/test_web_history.py; on main's code it fails (no `pastLinked`, rows drawn with `innerHTML=l.h` only).
- Fix: `pastLinked(h)` in a new part `agent_runner/page/091-history-links.logic.js` (own file so the shared exports line in 090-live.logic.js stays untouched) turns http(s) addresses in a row's markup into `<a class="hl" target="_blank" rel="noopener">`, across spans too; 092-history.js draws rows through it. Same test passes after.
- Tried first: the function in 021-history.logic.js, but the logic exports are one shared line in 090; moved it.
- A scrolled-up tap is not prevented by the touch handler (tap handling only applies at rest), so the browser follows the link.

**Not verified**
- A tap on a real phone opening the link: no chat with a URL in its history to drive headless here; covered by the node test and code reading of the touch handlers.
- An address wrapped onto two terminal rows is left plain (not linked to a cut-off part); filling the row is the sign it may wrap.
- Markdown `[label](url)` links keep only their label (the url is dropped when lines are built), so they are still not clickable.

Next: link wrapped addresses across rows and markdown links.
