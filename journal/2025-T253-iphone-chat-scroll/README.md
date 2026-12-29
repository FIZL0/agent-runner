# T253 iPhone chat scroll check

This check needs a real iPhone Safari swipe on the live run page. Headless chromium cannot reproduce iOS touch scrolling or the iOS keyboard and safe-area layout. The iPhone 15 here is only for iFizBox app UI scripts, not Safari, so I handed the check to a person.

**Not verified**: the iPhone scroll itself, because it needs a person with the phone.

## Ran
- tests/test_web_chat_phone_end.py (headless Chromium 390x844 with touch, busy chat): all checks pass; after swiping back, the last line sits above the reply box.
