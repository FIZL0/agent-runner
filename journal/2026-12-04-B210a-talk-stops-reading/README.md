# B210a Talk stops reading when left

Checked B836 (on main): every way out through render() calls talkAway(); queued replies dropped, a reply landing away stays silent, play buttons kept, sheet/drawer not leaving, no speechSynthesis call when nothing reads (B132). Covered.

The open difference: a reply asked before leaving that lands after coming back was read. Decided silent, per the person's words ("going to a different chat it should not play the next response"). talkAway() now marks the open wait away.

Reproduced: changed test_talk_left_b836's inTime check; it failed on main's code (own and run), passes after the fix.

**Not verified**: on the iPhone by hand (no device check needed for this script-level change; node driver covers both voices).
Next: none.
