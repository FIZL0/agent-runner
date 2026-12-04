# B210b Talk reads no next reply after the app is left

Reproduced: new cases in tests/test_web_talk_sound.py (test_talk_left_b836: hidReading, hidQueued, hidLands, hidAfter) failed on the base code for both voices: a queued reply stayed queued and was read once shown; a reply landing while hidden, or first polled after showing, was read.

Fix: the page's visibilitychange handler (185-mic.js, beside the B174 soundSeen call) on hide drops TK.later and marks the open wait away (as B210a's talkAway does). The reply being read is untouched (soundSeen as before). No speechSynthesis call added (B132).

New Talk chat: already silent on the base code (newTalk sets TK.wait=null, so talkHear ignores the old chat). Added a check (newOldReply in tests/test_web_talk.py); it passes before and after — no code change needed there.

Fix in 185-mic.js, not in 070-talk.logic.js / 170-talk.js as the brief's files guessed: the hide handler lives there.

**Not verified**: on the iPhone by hand (needs the device and a person; the node driver covers both voices). The newOldReply check was not mutation-tested (not shown failing with newTalk not clearing the wait).
Next: none.
