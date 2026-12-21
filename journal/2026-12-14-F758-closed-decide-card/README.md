# F758: a chat's DECIDE answered elsewhere shows as a closed card (concept K53, option A)

- `chat_settled.closed_card`: a chat's open DECIDE that was settled elsewhere (plan command, Needs you item, concept approved) becomes {id, question, options, pick, at}; the pick comes from the concept's build item answer when there is one.
- `session_now.live` moves such questions out of `ask`/`asks` into `closed`.
- `090-chats.js` `closedCard`: with no open question card, the newest closed one shows: "Answered · <time>", the question, the options with the pick ticked, no option buttons, a ✕ that puts it away (kept with the dismissed questions). Nothing is sent to the chat.
- Lab: `/live/<chat>` served from the fixture's `lab_live`; busy.json has c1 with an answered DECIDE. Screenshots here (390px, dark and light).

**Not verified**: the pick for a question settled by a plain plan command (not a concept) is not known, so the card says "Answered elsewhere" with nothing ticked; `at` for the question uses the chat's status time, which is an approximation.
