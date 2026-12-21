# T167: browser check of B1182 (chat DECIDE ending on /concept/K55)

What I did:
- Built the ask with the real `chat_question.ask_of` (fake run, K55's copy kept): page `/concept/K55`, concept K55, frame `concept/K55`.
- Took the run page's whole joined HTML (`web_urls.PAGE_TEXT`), added a script that draws `questionOptionsHTML(ask, …)`
  into the body, served it on a local `python3 -m http.server`, and opened it in headless chromium (`--dump-dom`, and `run shot --width 390`).
- With the copy kept: a concept card, frame `src="concept/K55?t=…"`, a full-screen button, and an "Open the concept page" link. No sideways overflow at 390px (shot.png).
- With no kept copy (frame ''): `<a class="btn qpage" href="http://127.0.0.1:8817/concept/K55?t=">Open the options page</a>`, a working link and not plain text.
- Tried first over file://: the link was missing, which is expected because conceptQuestionHTML only links http(s), and a live page is always http(s).
- The frame in the shot shows "Error response" only because the test server has no concept/K55. The real run page serves it.

No code change was needed.

**Not verified**: a real chat on the running runner's page, because no such chat question exists there now. The check used the page's own scripts and CSS in chromium instead.
