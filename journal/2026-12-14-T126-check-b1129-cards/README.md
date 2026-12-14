# T126: check B1129 (two DECIDE cards from chat c254)

What I did
- Live run page snapshot (`/snapshot`): no c254 card. The server started 12:57, before B1129 landed (13:34), so it serves old code; and c254's last answer (after the person's "these decisions did not pop up") repeats the two DECIDEs in words only, writing no option-tasks file, so by design (file_asks reads files since the last person turn) no card is due now.
- Ran main's code (B1129 in) on c254's real transcript cut at the answer that wrote dead-tailscale.json and k54-close.json (first 97 entries): `file_asks` gives both questions, but `chat_needs` gives ONE card (Tailscale). The K54 one is dropped by `chat_settled.settled_question` → `all_gone`: K54 is ticked in DONE.md while its build F763 still waits on the person's pick.
- Filed B1150 (low) for that.

**Not verified**
- Cards seen drawn on the live run page: the live server still runs pre-B1129 code and the chat no longer ends on a file-written question; restarting the person's run or posting into their chat was not mine to do.
