# B1036 Up next under Running now

- Reproduced: new tests/test_web_work_upnext.py on main's code: at 1280px with a slot working and only waiting tasks, the Up next section was not on the page (only its pill); empty queue showed no line either. 3 FAILs.
- Cause: F686 shows one section at a time; with an agent working it opens on Running, so Up next is hidden until its pill is tapped.
- Fix: on wide screens (container >=760px) Running now is followed by Up next (`workNextUnder`, `.worknext` in 040-plan.css); empty text now "Nothing queued.". Phone unchanged (hidden below 760px). Same test passes after.
- Brief named 020/050-chats.css; the real code is 145-work.js and 040-plan.css.

**Not verified**: none (looked at by test only, no screenshot by eye of a live run).
