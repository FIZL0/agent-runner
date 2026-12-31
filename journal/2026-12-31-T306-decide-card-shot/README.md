# T306 Screenshot of a DECIDE card (the check F892 skipped)

- The demo run has no DECIDE item, so `make_card.py` builds a static page: the run page's own CSS (all its `<style>` blocks) plus two cards drawn by the page's real `needTap` (run in node via tests/_web.logic_js), one DECIDE with a title and one BLOCKED, the same data as test_topic_first_f892.
- `run shot` at 390px, light and dark: card-390.png, card-390-dark.png. No sideways overflow. The DECIDE card shows the topic (title) as the heading, then the question in bold; the BLOCKED card is as before (question as the heading, title small). Matches F892 / K57 option A.
- The two cards touch with no gap: that comes from the harness (bare divs, not the page's list layout), not from the page.
- No code change was needed.

**Not verified**: the card inside the real run app with a live DECIDE ask (none open on this machine; making a fake ask on the live runner would show it to the person under Needs you). The harness uses the same script and CSS, so only the surrounding layout is untested.
