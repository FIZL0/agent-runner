# B162: Talk on iPhone: a press during a reply only stops it

Next: the person checks on iPhone Safari that, after a press stopped a reply, the second press (hold) hears words.

- Person's report (iOS 18.7, 0.101.0): holding the mic during a reply cut it, then the mic heard nothing ("aborted: No speech detected"). Their fix: the press during a reply only stops the reply; listening is a separate press.
- Reproduced: changed the B132 listen driver in tests/test_web_talk.py to expect that; on main's code it failed 3 checks (the press started a listen, and the hold stayed on).
- Fix: `listen()` in 171-talk-words.js returns after stopping the reply (voice and page clips), clearing TK.hold so the let-go sends nothing. An auto listen after a reply (TK.again) still listens. The older wait-for-voice/clip paths in `hear()` stay for the case a recognizer was still running.
- Same test passes after.

**Not verified**: on a real iPhone that the second press hears words: needs the person's phone and Safari (iphone15 tool drives iFizBox, not this page's mic with speech).
