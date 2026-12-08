# F689 Home back in the menu

F669 had turned the `home` view into the Needs you list. Now:
- `home` is Home again: `homeHTML` draws what it drew before 4876227f (greeting, Talk, box, chips, Needs you at a glance, Scheduled, the Running now and Up next lines, goals).
- a new `needs` view (`needsHTML`, 090-chats.js) is the Needs you list. When it is empty it shows what runs. It has a bell icon and the count.
- NAV, NAV_TOP and NAV_KEYS put Home first and Needs you second. The tab bar's Needs you button opens `needs`. `#need-<ID>` links open on `needs`. `#home`, a reload and no place at all land on Home.
- render map: `needs:()=>needsHTML()` is lazy, because test drivers stub only `homeHTML`.

Decisions: the phone tab bar keeps its 5 buttons. Home is in the ☰ menu (the sidebar drawer), not added as a 6th tab, which would crowd the mic. 090-chats.js was changed even though the brief did not list it, because Home's drawing lives there.

Failed first try: I put the functions in a new page file, but node drivers that pull single functions could not see it. I moved them into 090-chats.js.

Tests updated: test_web_home, test_web_home_start, test_web_shared (new test_home_row_f689), test_web_talk, test_web_work, test_web_chats_list, test_web_plan.

**Not verified**: no screenshot of the live run page. The node drivers draw the HTML, but nothing here rendered it in a browser.
Next: look at Home and Needs you on a phone width once landed.
