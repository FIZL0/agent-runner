# F708 Needs you item: one Open; opening it resumes its suspended chat

Did:
- The item's popup lost its 'Its page' link: the Open among its buttons (needBtns, same as on the card) opens the
  item's page. A card already had one Open only; the popup had both.
- Snapshot: a Needs you row with no open chat gets `chat_off`, its latest suspended chat
  (`suspended_chats` in ui_model_need.py: a chat about the item whose process ended, not closed by the person, with
  a transcript left). Opening the item (its popup, `needOpen`) sends `resume_chat` for it once per page load; its
  Chat button then opens the live chat (F209c1).
- Tests (tests/test_web_home.py): one Open and no 'Its page' in the popup (F162 and B955 tests updated), the
  resume on open (node driver), `suspended_chats` with stubs.

Decisions: "opening an item" is opening its popup (a tap on the card); the Open link to its page in a new tab does
not resume. A chat the person closed is never resumed. agent_runner/page/110-live.js (named in the brief) needed no
change.

Tried that failed: importing ui_model_need or web_session alone fails (they are parts exec'd into ui_model / web);
the test uses U.suspended_chats and the code reads the transcript through slots.transcript.

**Not verified**
- A real suspended chat resuming when its item is opened on the live run page: needs a run with such a chat; the
  page side and the snapshot side are tested apart with stubs.
