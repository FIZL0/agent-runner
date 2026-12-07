# F681 Settings: regrouped, short hints, Basics card (concept K43, option A + B's Basics)

- setting_words.py: new GROUPS (Basics, Pace and cost, Checks, Shipping, Models, Chats, Inbox, This device; Upkeep fold; the Project file groups as before). `_GROUP_OF` places each key and sets page order; WORDS' own first field stays the old group, used only for the home (`_OLD_HOME`), so no setting changes where it saves.
- `HINTS`: a hint of at most 6 words for every setting on the page and in Upkeep; the snapshot carries `hint`; the row shows it, the open row shows the full description.
- Basics card (accent border): tasks at once, ask me before publishing, review each task, chat model (renamed from "Chats" in Models); shown only there.
- Devices and access: plan sharing, notifications, sign-in, under one heading; Upkeep and Project file folds each get a jump pill.
- Values: editable values are bordered boxes (`.setbox`, `.setnum` with unit); usage limits have a used bar with a draggable limit mark (range input on the same field).
- models.kinds' raw table row moved to Upkeep: on the page it doubled the kinds rows (test_settings_bar counted 3 "Not saved yet").
- No "N more" folds existed inside groups; every setting shows in its group now.

Decisions:
- Mode picker left out: F665 (`[run] mode`) is not built; the Basics card gets it when F665 lands.
- Test settings (test command, quick test...) stay in Project file, not Checks: they are runner.toml-only rows and moving them to a page group would show them on This machine. 
- F163, F543, F671, F665, F667 are their own tasks; nothing of them built here. F666's Behaviour tab is replaced by the Checks and Shipping groups (concept A: no separate tab); F666 itself is not ticked here.
- The style rule went in docs/style/parts.md, as D18 split STYLE.md (an index now).

**Not verified**: dragging the limit mark by touch on a real phone (range input, checked only by rendering); dark theme look (screenshot in light only).
Next: put the mode picker atop Basics once F665 lands.
